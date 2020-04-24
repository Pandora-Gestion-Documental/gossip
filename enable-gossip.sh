#!/bin/bash

# This script enables gossip.py to run as a systemd service

# Create the service
echo "[Unit]
Description=Gossip Service
After=multi-user.target

[Install]
WantedBy=multi-user.target

[Service]
Type=simple
USER=$USER
ExecStart=/usr/bin/python3 $PWD/gossip.py
Restart=on-failure
RestartSec=30" >> /usr/lib/systemd/system/gossip.service

# Reload systemd
systemctl daemon-reload

# Enable and start service
systemctl enable atom-worker