from parking_lot.service.results import (
    CreateLotResult,
    LeaveResult,
    LookupResult,
    ParkResult,
    SlotLookupResult,
    StatusResult,
)


class OutputFormatter:
    """Formats service result objects into exact CLI output lines."""

    def format_create_lot(self, result: CreateLotResult) -> str:
        """Format create_parking_lot result."""
        if result.error is not None:
            return result.error
        return f"Created a parking lot with {result.usable_slot_count} usable slots"

    def format_park(self, result: ParkResult) -> str:
        """Format park result."""
        if result.error is not None:
            return result.error
        if result.is_full or result.allocated_slot is None:
            return "Sorry, parking lot is full"
        return f"Allocated slot: {result.allocated_slot.coordinate.format()}"

    def format_leave(self, result: LeaveResult) -> str:
        """Format leave result."""
        if result.error is not None:
            return result.error
        if result.freed_slot is None:
            return "Slot is already free"
        return f"Slot {result.freed_slot.coordinate.format()} is free"

    def format_status(self, result: StatusResult) -> list[str]:
        """Format status result as output lines."""
        if result.error is not None:
            return [result.error]
        if not result.entries:
            return ["Parking lot is empty"]

        rows_data: list[tuple[str, str, str]] = [
            (
                e.slot.coordinate.format(),
                e.vehicle.registration_number,
                e.vehicle.colour,
            )
            for e in result.entries
        ]
        slot_w: int = max(12, max(len(r[0]) for r in rows_data) + 2)
        reg_w: int = max(18, max(len(r[1]) for r in rows_data) + 2)

        lines: list[str] = [f"{'Slot':<{slot_w}}{'Registration No':<{reg_w}}Colour"]
        for slot_str, reg_str, colour in rows_data:
            lines.append(f"{slot_str:<{slot_w}}{reg_str:<{reg_w}}{colour}")
        return lines

    def format_lookup(self, result: LookupResult) -> str:
        """Format comma-separated lookup result."""
        if result.error is not None:
            return result.error
        return ", ".join(result.values) if result.values else "Not found"

    def format_slot_lookup(self, result: SlotLookupResult) -> str:
        """Format single-slot lookup result."""
        if result.error is not None:
            return result.error
        if result.slot is None:
            return "Not found"
        return result.slot.coordinate.format()
