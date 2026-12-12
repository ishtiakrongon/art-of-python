"""Application Service orchestrating domain, algorithms, UoW, and events."""

from __future__ import annotations

from typing import Literal

from .algorithms import (
    BookSortStrategy,
    CampusGraph,
    SortKey,
    shortest_transfer_route,
    timsort_books,
)
from .domain import (
    BookCopy,
    CopyNotFoundError,
    DeliveryRequest,
    DuplicateCopyError,
    Isbn,
)
from .events import (
    CopyLoaned,
    CopyReserved,
    CopyReturned,
    EventBus,
    TransferArrived,
    TransferDispatched,
)
from .persistence import LogisticsUnitOfWork

type SortField = Literal["title", "author", "branch"]


def _build_sort_key(field: SortField) -> SortKey:
    if field == "author":
        return lambda c: (c.author.casefold(), c.title.casefold(), c.copy_id)
    if field == "branch":
        return lambda c: (c.branch_code, c.title.casefold(), c.copy_id)
    return lambda c: (c.title.casefold(), c.author.casefold(), c.copy_id)


class CampusLogisticsService:
    """Use-case coordinator wired with explicit dependency injection."""

    def __init__(
        self,
        uow: LogisticsUnitOfWork,
        campus_graph: CampusGraph,
        event_bus: EventBus,
        sort_strategy: BookSortStrategy = timsort_books,
    ) -> None:
        self._uow = uow
        self._graph = campus_graph
        self._bus = event_bus
        self._sort_strategy = sort_strategy

    def register_copy(
        self,
        copy_id: str,
        isbn_text: str,
        title: str,
        author: str,
        branch_code: str,
    ) -> BookCopy:
        with self._uow as uow:
            if uow.catalog.get(copy_id) is not None:
                raise DuplicateCopyError(
                    f"Copy {copy_id!r} already exists in catalog."
                )
            item = BookCopy(
                copy_id=copy_id,
                isbn=Isbn(isbn_text),
                title=title,
                author=author,
                branch_code=branch_code,
            )
            uow.catalog.save(item)
            uow.commit()
            return item

    def get_copy(self, copy_id: str) -> BookCopy:
        with self._uow as uow:
            found = uow.catalog.get(copy_id)
            if found is None:
                raise CopyNotFoundError(f"Unknown copy_id: {copy_id!r}.")
            uow.commit()
            return found

    def reserve_copy(self, copy_id: str, borrower: str) -> BookCopy:
        with self._uow as uow:
            item = uow.catalog.get(copy_id)
            if item is None:
                raise CopyNotFoundError(f"Unknown copy_id: {copy_id!r}.")
            item.reserve(borrower)
            uow.catalog.save(item)
            uow.commit()

        assert item.borrower is not None
        self._bus.publish(
            CopyReserved(
                copy_id=item.copy_id,
                borrower=item.borrower,
                branch_code=item.branch_code,
            )
        )
        return item

    def checkout_copy(self, copy_id: str, borrower: str) -> BookCopy:
        with self._uow as uow:
            item = uow.catalog.get(copy_id)
            if item is None:
                raise CopyNotFoundError(f"Unknown copy_id: {copy_id!r}.")
            item.checkout(borrower)
            uow.catalog.save(item)
            uow.commit()

        assert item.borrower is not None
        self._bus.publish(
            CopyLoaned(
                copy_id=item.copy_id,
                borrower=item.borrower,
                branch_code=item.branch_code,
            )
        )
        return item

    def request_transfer(
        self, copy_id: str, destination_branch: str
    ) -> DeliveryRequest:
        """Atomically dispatch a copy and route it via Dijkstra."""
        dest = destination_branch.strip().upper()
        with self._uow as uow:
            item = uow.catalog.get(copy_id)
            if item is None:
                raise CopyNotFoundError(f"Unknown copy_id: {copy_id!r}.")
            origin = item.branch_code

            # Step 1: mutate copy state & persist inside transaction
            item.dispatch_transfer(dest)
            uow.catalog.save(item)

            # Step 2: compute shortest path (may raise RouteNotFoundError!)
            route_result = shortest_transfer_route(self._graph, origin, dest)

            # Step 3: record delivery request and commit atomically
            request_id = f"TR-{len(uow.deliveries) + 1:03d}"
            delivery = DeliveryRequest(
                request_id=request_id,
                copy_id=item.copy_id,
                origin_branch=origin,
                destination_branch=dest,
                route=route_result.path,
                total_minutes=route_result.total_minutes,
            )
            uow.deliveries.append(delivery)
            uow.commit()

        # Publish event strictly AFTER commit succeeds
        self._bus.publish(
            TransferDispatched(
                request_id=delivery.request_id,
                copy_id=delivery.copy_id,
                origin_branch=delivery.origin_branch,
                destination_branch=delivery.destination_branch,
                route=delivery.route,
                total_minutes=delivery.total_minutes,
            )
        )
        return delivery

    def receive_transfer(self, copy_id: str) -> BookCopy:
        with self._uow as uow:
            item = uow.catalog.get(copy_id)
            if item is None:
                raise CopyNotFoundError(f"Unknown copy_id: {copy_id!r}.")
            item.receive_transfer()
            uow.catalog.save(item)
            uow.commit()

        self._bus.publish(
            TransferArrived(
                copy_id=item.copy_id,
                branch_code=item.branch_code,
            )
        )
        return item

    def return_copy(self, copy_id: str) -> BookCopy:
        with self._uow as uow:
            item = uow.catalog.get(copy_id)
            if item is None:
                raise CopyNotFoundError(f"Unknown copy_id: {copy_id!r}.")
            item.return_to_shelf()
            uow.catalog.save(item)
            uow.commit()

        self._bus.publish(
            CopyReturned(
                copy_id=item.copy_id,
                branch_code=item.branch_code,
            )
        )
        return item

    def list_catalog(self, sort_by: SortField = "title") -> list[BookCopy]:
        with self._uow as uow:
            items = uow.catalog.list_all()
            uow.commit()
        return self._sort_strategy(items, _build_sort_key(sort_by))

    def list_deliveries(self) -> list[DeliveryRequest]:
        with self._uow as uow:
            records = list(uow.deliveries)
            uow.commit()
        return records
