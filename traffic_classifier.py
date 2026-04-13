"""
Traffic Classification System - SDN/OpenFlow Controller (POX)
Classifies TCP, UDP, ICMP packets and maintains statistics.
Author: [Your Name]
"""

from pox.core import core
from pox.lib.util import dpid_to_str
import pox.openflow.libopenflow_01 as of
from pox.lib.packet.ethernet import ethernet
from pox.lib.packet.ipv4 import ipv4
from pox.lib.packet.icmp import icmp
from pox.lib.packet.tcp import tcp
from pox.lib.packet.udp import udp
import time

log = core.getLogger()

# ── Global statistics dictionary ──────────────────────────────────────────────
stats = {
    "TCP":  {"count": 0, "bytes": 0},
    "UDP":  {"count": 0, "bytes": 0},
    "ICMP": {"count": 0, "bytes": 0},
    "OTHER":{"count": 0, "bytes": 0},
}

# ── MAC learning table (maps MAC → port, per switch) ──────────────────────────
mac_table = {}   # { dpid: { mac: port } }

# ── Protocol numbers ───────────────────────────────────────────────────────────
PROTO_ICMP = 1
PROTO_TCP  = 6
PROTO_UDP  = 17


def classify_packet(ip_pkt):
    """Return protocol string for an IPv4 packet."""
    if ip_pkt.protocol == PROTO_TCP:
        return "TCP"
    elif ip_pkt.protocol == PROTO_UDP:
        return "UDP"
    elif ip_pkt.protocol == PROTO_ICMP:
        return "ICMP"
    else:
        return "OTHER"


def print_stats():
    """Pretty-print current traffic statistics."""
    total = sum(v["count"] for v in stats.values())
    log.info("=" * 55)
    log.info("  TRAFFIC CLASSIFICATION STATISTICS")
    log.info("=" * 55)
    for proto, data in stats.items():
        pct = (data["count"] / total * 100) if total > 0 else 0
        log.info("  %-6s | Packets: %-6d | Bytes: %-8d | %.1f%%"
                 % (proto, data["count"], data["bytes"], pct))
    log.info("  TOTAL  | Packets: %-6d" % total)
    log.info("=" * 55)


class TrafficClassifier(object):
    """
    One instance per connected OpenFlow switch.
    Handles packet_in events, classifies traffic, installs flow rules.
    """

    def __init__(self, connection):
        self.connection = connection
        self.dpid = connection.dpid
        mac_table[self.dpid] = {}

        # Listen to this switch's events
        connection.addListeners(self)
        log.info("Switch %s connected — Traffic Classifier ready." %
                 dpid_to_str(self.dpid))

    # ── Helper: send a raw packet out a port ──────────────────────────────────
    def _flood(self, event):
        msg = of.ofp_packet_out()
        msg.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
        msg.data = event.ofp
        msg.in_port = event.port
        self.connection.send(msg)

    # ── Helper: install a flow rule ───────────────────────────────────────────
    def _install_flow(self, match, out_port, priority=10,
                      idle_timeout=30, hard_timeout=120):
        msg = of.ofp_flow_mod()
        msg.match = match
        msg.priority = priority
        msg.idle_timeout = idle_timeout
        msg.hard_timeout = hard_timeout
        msg.actions.append(of.ofp_action_output(port=out_port))
        self.connection.send(msg)

    # ── Main event handler ────────────────────────────────────────────────────
    def _handle_PacketIn(self, event):
        packet  = event.parsed          # full parsed packet
        in_port = event.port
        dpid    = self.dpid

        if not packet.parsed:
            log.warning("Unparsed packet — ignoring.")
            return

        # 1. MAC learning
        src_mac = str(packet.src)
        dst_mac = str(packet.dst)
        mac_table[dpid][src_mac] = in_port

        # 2. Determine output port
        if dst_mac in mac_table[dpid]:
            out_port = mac_table[dpid][dst_mac]
        else:
            out_port = None   # will flood

        # 3. Classify if IPv4
        ip_pkt = packet.find("ipv4")
        if ip_pkt:
            proto = classify_packet(ip_pkt)

            # Update stats
            stats[proto]["count"] += 1
            stats[proto]["bytes"] += len(packet)

            src_ip = str(ip_pkt.srcip)
            dst_ip = str(ip_pkt.dstip)

            log.info("[%s] %s → %s  |  proto=%-5s  port_in=%d  port_out=%s"
                     % (dpid_to_str(dpid), src_ip, dst_ip, proto,
                        in_port, str(out_port) if out_port else "FLOOD"))

            # Print stats every 10 classified packets
            total = sum(v["count"] for v in stats.values())
            if total % 10 == 0:
                print_stats()

            # 4. Install flow rule (only if we know the output port)
            if out_port is not None:
                match = of.ofp_match()
                match.dl_type = 0x0800          # IPv4
                match.nw_src  = ip_pkt.srcip
                match.nw_dst  = ip_pkt.dstip
                match.nw_proto = ip_pkt.protocol

                # Higher priority for TCP/UDP so we can tune later
                priority = 20 if proto in ("TCP", "UDP") else 15
                self._install_flow(match, out_port, priority=priority)

                # Also send this packet out immediately
                msg = of.ofp_packet_out()
                msg.actions.append(of.ofp_action_output(port=out_port))
                msg.data  = event.ofp
                msg.in_port = in_port
                self.connection.send(msg)
                return

        # 5. Fallback: flood (ARP, unknown dst, non-IP)
        self._flood(event)


# ── Component launcher ────────────────────────────────────────────────────────
class TrafficClassifierApp(object):
    """Top-level POX component. Spawns a TrafficClassifier per switch."""

    def __init__(self):
        log.info("Traffic Classification System starting…")
        core.openflow.addListeners(self)

    def _handle_ConnectionUp(self, event):
        TrafficClassifier(event.connection)

    def _handle_ConnectionDown(self, event):
        dpid = event.connection.dpid
        log.info("Switch %s disconnected." % dpid_to_str(dpid))
        print_stats()   # dump final stats when switch leaves


def launch():
    """Entry point called by POX."""
    core.registerNew(TrafficClassifierApp)
