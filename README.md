# Assignment 8 – Distributed IoT Smart Home System

## Overview
This project implements a distributed IoT system where two smart houses generate sensor data and store it in separate NeonDB databases. A TCP client-server system is used to process queries across both databases.

## Architecture
IoT Devices (DataNiz) → MQTT Broker → NeonDB → TCP Server → TCP Client

## Components
Each smart house contains:
- Smart Refrigerator
  - Thermistor
  - Ammeter
  - Moisture
- Smart Dishwasher
  - Ammeter_dishwasher
  - Water_dishwasher

## Distributed Design
Each house maintains its own NeonDB database. The TCP server connects to both databases and combines data to answer supported queries.

## Metadata
Metadata was used in DataNiz to identify:
- house ownership
- device type
- location

Example metadata:
- house = House_A / House_B
- device_type = fridge / dishwasher
- location = kitchen

## Supported Queries
1. What is the average moisture inside our kitchen fridges in the past hours, week and month?
2. What is the average water consumption per cycle across our smart dishwashers in the past hour, week and month?
3. Which house consumed more electricity in the past 24 hours, and by how much?

## Files
- `server.py` → TCP server that connects to both NeonDB databases
- `client.py` → TCP client that sends one of the supported queries

## Requirements
Install Python package:
```bash
python3 -m pip install psycopg2-binary