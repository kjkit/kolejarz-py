class NewDayException(Exception):
    """Exception raised when the game time rolls over to a new day."""
    pass

class GameTime:
    def __init__(self, hour: int = 0, minute: int = 0):
        self._hour = 0
        self._minute = 0
        self._second = 0
        self._unit = 10  # Default tick unit in seconds
        
        if not self.set_time(hour, minute):
            self._hour = 0
            self._minute = 0
            self._second = 0

    @property
    def hour(self) -> int:
        return self._hour

    @property
    def minute(self) -> int:
        return self._minute

    @property
    def second(self) -> int:
        return self._second

    def get_time_int(self) -> int:
        """Returns time as HHMM integer, e.g. 1237 for 12:37."""
        return self._hour * 100 + self._minute

    def tick(self) -> None:
        """Increments time by the tick unit. Raises NewDayException on rollover to 00:00."""
        self._second += self._unit
        if self._second >= 60:
            self._minute += 1
            self._second = abs(60 - self._second)
            
        if self._minute == 60:
            self._hour += 1
            self._minute = 0
            
        if self._hour == 24:
            self._hour = 0
            raise NewDayException("New day started")

    def set_time(self, hour: int, minute: int, second: int = 0) -> bool:
        """Sets the clock. Returns True if successful, False otherwise."""
        if 0 <= hour <= 24 and 0 <= minute <= 59:
            self._hour = hour
            self._minute = minute
            self._second = second
            return True
        return False

    def unit(self, new_unit: int = 0) -> int:
        """Gets or sets the tick unit. New unit must be a divisor of 60."""
        if new_unit <= 0:
            return self._unit
        
        if 60 % new_unit == 0:
            self._unit = new_unit
        else:
            self._unit = 10
            
        return self._unit

    def __str__(self) -> str:
        return f"{self._hour:02d}:{self._minute:02d}:{self._second:02d}"
