"""Constants for the Pool Modbus Relays integration."""

DOMAIN = "pool_modbus_relays"

CONF_HOST = "host"
CONF_PORT = "port"
CONF_UNIT_ID = "unit_id"
CONF_RELAY_COUNT = "relay_count"
CONF_INPUT_COUNT = "input_count"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_RELAYS = "relays"
CONF_INPUTS = "inputs"
CONF_CHANNEL = "channel"
CONF_NAME = "name"
CONF_INVERT = "invert"

DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
DEFAULT_RELAY_COUNT = 8
DEFAULT_INPUT_COUNT = 8
DEFAULT_SCAN_INTERVAL = 5
DEFAULT_TIMEOUT = 5

# Waveshare Modbus POE ETH Relay mapping
COIL_RELAY_BASE = 0
DISCRETE_INPUT_BASE = 0

DEFAULT_RELAY_NAMES = [
    "Cascade",
    "Éclairage piscine",
    "Pompe chlore",
    "Pompe pH",
    "Alim PAC",
    "Relais 6",
    "Relais 7",
    "Relais 8",
]

DEFAULT_INPUT_NAMES = [
    "Volet ouvert",
    "PAC en marche",
    "Bidon chlore OK",
    "Bidon pH OK",
    "Entrée 5",
    "Entrée 6",
    "Entrée 7",
    "Entrée 8",
]
