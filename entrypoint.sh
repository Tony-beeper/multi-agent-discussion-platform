#!/bin/bash

# Start SSH server in background
/usr/sbin/sshd

# Start uvicorn in foreground
exec uvicorn main:app --host 0.0.0.0 --port 8000 --reload
