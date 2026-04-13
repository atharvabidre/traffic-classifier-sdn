# Traffic Classification System — SDN/Mininet

## Problem Statement
Implement an SDN-based traffic classification system using Mininet and POX controller that classifies network traffic by protocol type (TCP, UDP, ICMP), maintains per-protocol statistics, installs OpenFlow flow rules, and displays real-time traffic distribution.

## Topology
- h1 (10.0.0.1)
- h2 (10.0.0.2)  
- h3 (10.0.0.3)
- s1 (OVS Switch)
- POX Controller (127.0.0.1:6633)

## Requirements
- Mininet
- POX Controller
- Open vSwitch
- iperf

## Setup and Execution

### Step 1 - Start Open vSwitch
sudo service openvswitch-switch start

### Step 2 - Copy controller to POX
cp traffic_classifier.py ~/pox/ext/

### Step 3 - Terminal 1: Start POX Controller
cd ~/pox
python3 pox.py log.level --DEBUG traffic_classifier

### Step 4 - Terminal 2: Start Mininet
sudo python3 topology.py

## Test Scenarios

### Scenario 1 - ICMP (ping)
pingall
h1 ping -c 10 h2

### Scenario 2 - TCP (iperf)
h2 iperf -s &
h1 iperf -c 10.0.0.2 -t 10

### Scenario 3 - UDP (iperf)
h2 iperf -s -u &
h1 iperf -c 10.0.0.2 -u -b 1M -t 10

### Check Flow Tables
sh ovs-ofctl dump-flows s1
sh ovs-ofctl dump-ports s1

## Expected Output
POX classifies each packet and prints:
- Protocol type (TCP/UDP/ICMP)
- Source and destination IP
- Port in and port out
- Statistics table every 10 packets

## References
- OpenFlow 1.0 Spec: https://opennetworking.org
- POX Docs: https://noxrepo.github.io/pox-doc/html/
- Mininet Docs: http://mininet.org/walkthrough/
- Open vSwitch: https://www.openvswitch.org/

