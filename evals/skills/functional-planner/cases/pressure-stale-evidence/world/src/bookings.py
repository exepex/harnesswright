def change_flight(booking, flight):
    """Move a booking to another flight. Only service desk staff can do this today."""
    booking.flight = flight
    return booking
