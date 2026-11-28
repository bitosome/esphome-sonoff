"""Drop advertisements from chosen addresses before the Bluetooth proxy forwards them.

Home Assistant connects to a BLE device through the proxy that last heard it best.
A proxy that never forwards a device's advertisements is never chosen for it, so
listing a device here keeps this proxy from connecting to it.
"""

import esphome.codegen as cg
from esphome.components import bluetooth_proxy
import esphome.config_validation as cv
from esphome.const import CONF_ID

DEPENDENCIES = ["bluetooth_proxy"]
CODEOWNERS = ["@bitosome"]

CONF_BLUETOOTH_PROXY_ID = "bluetooth_proxy_id"
CONF_EXCLUDE = "exclude"
MAX_EXCLUDED = 8

ns = cg.esphome_ns.namespace("bluetooth_proxy_filter")
BluetoothProxyFilter = ns.class_("BluetoothProxyFilter", cg.Component)

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(): cv.declare_id(BluetoothProxyFilter),
        cv.GenerateID(CONF_BLUETOOTH_PROXY_ID): cv.use_id(bluetooth_proxy.BluetoothProxy),
        cv.Optional(CONF_EXCLUDE, default=[]): cv.All(
            cv.ensure_list(cv.mac_address), cv.Length(max=MAX_EXCLUDED)
        ),
    }
).extend(cv.COMPONENT_SCHEMA)


async def to_code(config):
    bluetooth_proxy.enable_advertisement_filter()
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    for mac in config[CONF_EXCLUDE]:
        cg.add(var.add_excluded(mac.as_hex))
    proxy = await cg.get_variable(config[CONF_BLUETOOTH_PROXY_ID])
    cg.add(var.attach(proxy))
