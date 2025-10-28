#!/usr/bin/env python3
"""
Camera device auto-detection script.

This script detects USB camera devices by name and returns the device path.
"""

import subprocess
import re
import sys


def detect_camera_device(device_name_keyword: str = None) -> str:
    """
    Detect camera device path by device name keyword.

    Args:
        device_name_keyword: Keyword to search in device name (e.g., 'eMeet', 'C960')
                            If None, returns the first available device

    Returns:
        Device path (e.g., '/dev/video0') or '/dev/video0' as fallback
    """
    try:
        # Run v4l2-ctl --list-devices
        result = subprocess.run(
            ['v4l2-ctl', '--list-devices'],
            capture_output=True,
            text=True,
            check=True
        )

        # Parse output
        lines = result.stdout.strip().split('\n')
        current_device_name = None
        devices = []

        for line in lines:
            # Device name line (doesn't start with tab/space)
            if line and not line.startswith(('\t', ' ')):
                current_device_name = line.strip()
            # Device path line (starts with tab/space)
            elif line.strip().startswith('/dev/video'):
                device_path = line.strip()
                if current_device_name:
                    devices.append({
                        'name': current_device_name,
                        'path': device_path
                    })

        # If no keyword provided, return first device
        if not device_name_keyword:
            if devices:
                return devices[0]['path']
            else:
                print("Warning: No camera devices found, using default /dev/video0")
                return '/dev/video0'

        # Search for device with keyword
        for device in devices:
            if device_name_keyword.lower() in device['name'].lower():
                print(f"Found camera: {device['name']} at {device['path']}")
                return device['path']

        # If not found, use first available device
        if devices:
            print(f"Warning: Camera with keyword '{device_name_keyword}' not found")
            print(f"Using first available device: {devices[0]['name']} at {devices[0]['path']}")
            return devices[0]['path']

        # Fallback to default
        print("Warning: No camera devices found, using default /dev/video0")
        return '/dev/video0'

    except subprocess.CalledProcessError:
        print("Error: v4l2-ctl command failed")
        return '/dev/video0'
    except Exception as e:
        print(f"Error detecting camera: {str(e)}")
        return '/dev/video0'


if __name__ == '__main__':
    keyword = sys.argv[1] if len(sys.argv) > 1 else None
    device_path = detect_camera_device(keyword)
    print(device_path)
