def change_flight(booking, flight):
    """Move a booking to another flight. Staff only today."""
    booking.flight = flight
    return booking
