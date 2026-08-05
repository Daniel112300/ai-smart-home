"""Development-only hardware safety defaults.

The final ESP32-S3 board mapping must be confirmed by the Hardware Developer.
"""

RESERVED_GPIO_NUMBERS = frozenset({0, 3, 19, 20, 45, 46})

SUPPORTED_DEVICE_TYPES = frozenset(
    {
        "relay_light",
        "relay",
        "sensor",
        "temperature_humidity_sensor",
        "ir_device",
        "fan",
        "other",
    }
)

SUPPORTED_CAPABILITIES = frozenset(
    {
        "switch",
        "dimmer",
        "temperature_sensor",
        "humidity_sensor",
        "presence_sensor",
        "infrared_ac",
        "fan_speed",
    }
)
