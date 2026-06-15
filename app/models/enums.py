from enum import StrEnum


class ScreeningStatus(StrEnum):
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    CHECK_IN_OPEN = "check_in_open"
    FINISHED = "finished"
    CANCELLED = "cancelled"


class ReservationStatus(StrEnum):
    CONFIRMED = "confirmed"
    WAITLISTED = "waitlisted"
    CHECKED_IN = "checked_in"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


ACTIVE_SCREENING_STATUSES = {
    ScreeningStatus.DRAFT.value,
    ScreeningStatus.SCHEDULED.value,
    ScreeningStatus.CHECK_IN_OPEN.value,
}

TERMINAL_SCREENING_STATUSES = {ScreeningStatus.FINISHED.value, ScreeningStatus.CANCELLED.value}

ALLOWED_SCREENING_TRANSITIONS = {
    ScreeningStatus.DRAFT.value: {ScreeningStatus.SCHEDULED.value, ScreeningStatus.CANCELLED.value},
    ScreeningStatus.SCHEDULED.value: {ScreeningStatus.CHECK_IN_OPEN.value, ScreeningStatus.CANCELLED.value},
    ScreeningStatus.CHECK_IN_OPEN.value: {ScreeningStatus.FINISHED.value, ScreeningStatus.CANCELLED.value},
    ScreeningStatus.FINISHED.value: set(),
    ScreeningStatus.CANCELLED.value: set(),
}

ACTIVE_RESERVATION_STATUSES = {
    ReservationStatus.CONFIRMED.value,
    ReservationStatus.WAITLISTED.value,
    ReservationStatus.CHECKED_IN.value,
}

