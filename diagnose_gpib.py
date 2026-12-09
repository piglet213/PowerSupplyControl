#!/usr/bin/env python
# -*- coding: utf-8 -*-
import pyvisa

try:
    rm = pyvisa.ResourceManager()
    print("Available VISA Resources:")
    resources = rm.list_resources()
    for res in resources:
        print(f" - {res}")
        
    if not resources:
        print("No resources found. Check drivers and connections.")

except Exception as e:
    print(f"Error listing resources: {e}")
