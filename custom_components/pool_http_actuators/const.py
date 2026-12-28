"""Constants for the Pool HTTP Actuators integration."""

DOMAIN = "pool_http_actuators"

CONF_HOST = "host"
CONF_PORT = "port"
CONF_ACTUATORS = "actuators"
CONF_ON_PATH = "on_path"
CONF_OFF_PATH = "off_path"
CONF_ACTUATOR_ID = "actuator_id"
CONF_KIND = "kind"
CONF_API_TOKEN = "api_token"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_COMMANDS_ENABLED = "commands_enabled"

KIND_HTTP = "http"
KIND_DREAMLINE = "dreamline"

DEFAULT_PORT = 80
DEFAULT_TIMEOUT = 10
DEFAULT_SCAN_INTERVAL = 15
DREAMLINE_TIMEOUT = 20

MANUFACTURER = "Poolex"
MODEL = "Dreamline"

# Options flow steps
STEP_ADD = "add"
STEP_REMOVE = "remove"
