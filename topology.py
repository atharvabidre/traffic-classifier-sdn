"""
Custom Mininet Topology for Traffic Classification System
3 hosts + 1 switch, connected to POX controller
"""

from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink


def build_topology():
    """
    Topology:
        h1 (10.0.0.1) ─┐
        h2 (10.0.0.2) ─┤─ s1 ──── POX Controller (127.0.0.1:6633)
        h3 (10.0.0.3) ─┘
    """
    net = Mininet(
        controller=RemoteController,
        switch=OVSSwitch,
        link=TCLink,
        autoSetMacs=True
    )

    info("*** Creating controller\n")
    c0 = net.addController(
        "c0",
        controller=RemoteController,
        ip="127.0.0.1",
        port=6633
    )

    info("*** Creating switch\n")
    s1 = net.addSwitch("s1")

    info("*** Creating hosts\n")
    h1 = net.addHost("h1", ip="10.0.0.1/24")
    h2 = net.addHost("h2", ip="10.0.0.2/24")
    h3 = net.addHost("h3", ip="10.0.0.3/24")

    info("*** Creating links\n")
    net.addLink(h1, s1, bw=10)   # 10 Mbps links
    net.addLink(h2, s1, bw=10)
    net.addLink(h3, s1, bw=10)

    info("*** Starting network\n")
    net.start()

    info("\n=== Traffic Classification Topology ===\n")
    info("  h1: 10.0.0.1\n")
    info("  h2: 10.0.0.2\n")
    info("  h3: 10.0.0.3\n")
    info("  Controller: POX @ 127.0.0.1:6633\n")
    info("=======================================\n\n")

    info("*** Running CLI (type 'exit' to quit)\n")
    CLI(net)

    info("*** Stopping network\n")
    net.stop()


if __name__ == "__main__":
    setLogLevel("info")
    build_topology()
