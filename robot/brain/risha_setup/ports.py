"""The named ports of design 2.13 (and the eyes and the crown of 3.6), each with a robot implementation that "needs
the robot". A robot implementation raises NeedsRobot("<what it stands for>") until it is built on the Pi; the fakes
are in fakes.py. The table ROBOT_PORTS says what each one stands for; the record repeats it."""
from __future__ import annotations


class NeedsRobot(RuntimeError):
    """This part runs only on the robot (its hardware, its operating system or its users)."""


ROBOT_PORTS = {
    "EyesPort": "the two eye boards behind mindd: the set-up ring and frame, the code on the LEFT eye, the "
                "fingerprint on the RIGHT eye (spec brain.local_page.pairing; displays). setupd reaches them only "
                "through the link (LinkEyes); the eye boards and their drawing need the robot",
    "CrownPort": "the crown electrode on the head, read by the eye board, reported to mindd as crown_hold(held_s, "
                 "started) and forwarded to setupd as the link event `crown`; the hold timing needs the robot",
    "NetworkPort": "NetworkManager through polkit: the robot's own addresses and interfaces (home network and the "
                   "set-up access point), the access point, scanning and joining Wi-Fi",
    "MdnsPort": "the system's mDNS responder publishing risha.local (IPv4 only), configured never to rename itself",
    "FactoryData": "the factory card data: the access point's password and the robot's printed name",
    "UnitControl": "systemd through polkit: start and stop of the two mode targets",
    "SshPort": "the root helper units for SSH (written, not installed: CH-23)",
    "ResetPort": "the root helper for factory reset: erase the LUKS key slots, then make afresh",
    "FileOwner": "real Linux users and groups (setup, risha, mcp) for chown by the root helper",
    "HouseServerPort": "the house server on the home network (stage S2)",
    "McpProbePort": "network MCP servers' tool lists (stages S2 and S3)",
}


class EyesPort:
    def ring(self, on: bool, seconds: int = 0, kind: str = "ring", text: str | None = None): ...
    def code(self, code: str, seconds: int): ...
    def fingerprint(self, text: str, seconds: int): ...
    def clear(self): ...


class LinkEyes(EyesPort):
    """The product's eyes port: every eye call is a link verb to mindd, which owns the eyes (design 3.6). Returns
    the reply (or raises MindDown); the code goes only into `show_code`, nowhere else."""

    def __init__(self, link):
        self.link = link

    async def ring(self, on, seconds=0, kind="ring", text=None):
        args = {"on": bool(on), "seconds": int(seconds), "kind": kind}
        if text is not None:
            args["text"] = text
        return await self.link.request("setup_ring", **args)

    async def code(self, code, seconds):
        return await self.link.request("show_code", code=code, seconds=int(seconds))

    async def fingerprint(self, text, seconds):
        return await self.link.request("show_fingerprint", text=text, seconds=int(seconds))

    async def clear(self):
        return await self.link.request("clear_setup")


class NetworkPort:
    def addresses(self) -> list: raise NeedsRobot("NetworkPort.addresses")
    def interfaces(self) -> dict: raise NeedsRobot("NetworkPort.interfaces")
    def ap_start(self, ssid, password): raise NeedsRobot("NetworkPort.ap_start")
    def ap_stop(self): raise NeedsRobot("NetworkPort.ap_stop")
    def scan(self): raise NeedsRobot("NetworkPort.scan")
    def connect(self, ssid, password): raise NeedsRobot("NetworkPort.connect")


class MdnsPort:
    def publish(self, name, ipv4): raise NeedsRobot("MdnsPort.publish")
    def on_conflict(self, callback): raise NeedsRobot("MdnsPort.on_conflict")


class FactoryData:
    def ap_password(self): raise NeedsRobot("FactoryData.ap_password")
    def robot_name(self): raise NeedsRobot("FactoryData.robot_name")


class UnitControl:
    def start(self, unit): raise NeedsRobot("UnitControl.start")
    def stop(self, unit): raise NeedsRobot("UnitControl.stop")
    def active(self, unit): raise NeedsRobot("UnitControl.active")


class SshPort:
    def set_owner_key(self, line): raise NeedsRobot("SshPort.set_owner_key")
    def enable(self): raise NeedsRobot("SshPort.enable")
    def disable(self): raise NeedsRobot("SshPort.disable")
    def state(self): raise NeedsRobot("SshPort.state")


class ResetPort:
    def factory_reset(self): raise NeedsRobot("ResetPort.factory_reset")


class FileOwner:
    def chown(self, path, user, group): raise NeedsRobot("FileOwner.chown")


class HouseServerPort:
    def devices(self): raise NeedsRobot("HouseServerPort.devices")
    def scene_devices(self, entity_id): raise NeedsRobot("HouseServerPort.scene_devices")
    def sources(self, entity_id): raise NeedsRobot("HouseServerPort.sources")


class McpProbePort:
    def tools(self, server): raise NeedsRobot("McpProbePort.tools")


class Ports:
    """The ports one setupd uses. The robot's set is RobotPorts(); tests use fakes.FakePorts()."""

    def __init__(self, network, mdns, factory, units, ssh, reset, owner, house=None, probe=None):
        self.network, self.mdns, self.factory, self.units = network, mdns, factory, units
        self.ssh, self.reset, self.owner, self.house, self.probe = ssh, reset, owner, house, probe


def robot_ports() -> Ports:
    return Ports(NetworkPort(), MdnsPort(), FactoryData(), UnitControl(), SshPort(), ResetPort(), FileOwner(),
                 HouseServerPort(), McpProbePort())
