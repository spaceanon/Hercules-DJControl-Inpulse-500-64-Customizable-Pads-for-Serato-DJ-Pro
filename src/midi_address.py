"""MIDI route keys. Legacy channel-16 notes retain their original integer keys."""

LEGACY_CHANNEL = 16
CC_BASE = 2048
FX_SELECTION_BASE = 4096


def fx_selection_parts(key):
    """Local Select FX keys identify one value on a real absolute CC input."""
    if type(key) is not int or key < FX_SELECTION_BASE:
        return None
    address, value = divmod(key - FX_SELECTION_BASE, 128)
    if CC_BASE + 128 <= address < FX_SELECTION_BASE and address % 128 < 120:
        return address, value
    return None


def fx_selection_key(address, value):
    if type(address) is not int or type(value) is not int or not 0 <= value <= 127:
        raise ValueError("Invalid FX selection value or MIDI address.")
    key = FX_SELECTION_BASE + address * 128 + value
    if fx_selection_parts(key) != (address, value):
        raise ValueError("Select FX requires a prepared absolute CC input.")
    return key


def route_key(channel, number, cc=False):
    if type(channel) is not int or type(number) is not int or not 1 <= channel < LEGACY_CHANNEL or not 0 <= number < 128:
        raise ValueError("Invalid prepared MIDI address.")
    return (CC_BASE if cc else 0) + channel * 128 + number


def route_address(key):
    if key >= FX_SELECTION_BASE:
        parts = fx_selection_parts(key)
        if parts is None:
            raise ValueError("Invalid FX selection route.")
        key = parts[0]
    if 0 <= key < 128:
        return LEGACY_CHANNEL, key, False
    cc = key >= CC_BASE
    channel, number = divmod(key - (CC_BASE if cc else 0), 128)
    if not 1 <= channel < LEGACY_CHANNEL:
        raise ValueError("Invalid prepared MIDI address.")
    return channel, number, cc


def address_label(key):
    channel, number, cc = route_address(key)
    return f"Channel {channel} · {'CC' if cc else 'Note'} {number}"


def valid_prepared_key(key):
    if type(key) is not int or key < 128:
        return False
    try:
        _, number, cc = route_address(key)
        return not cc or number < 120
    except ValueError:
        return False


def control_address(control):
    """XML Note On/Off share a note address. Control Change is independent."""
    event = control.get("event_type")
    if event not in {"Note On", "Note Off", "Control Change"}:
        return None
    channel, number = int(control.attrib["channel"]), int(control.attrib["control"])
    if not 1 <= channel <= LEGACY_CHANNEL or not 0 <= number < 128:
        raise ValueError("A source MIDI address is out of range.")
    return channel, number, event == "Control Change"
