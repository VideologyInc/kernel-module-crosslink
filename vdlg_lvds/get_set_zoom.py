#!/usr/bin/env python3

"""

File:   get_set_zoom.py

2026.1217.  Created to use Visca commands to get / set zoom scale of a ZoomBlock camera.

By:			jye@videologyinc.com

"""

import argparse

# convert /dev/video0 to /dev/v4l-subdev3 etc.
from vdlg_lvds.zoomblock_settings import device_to_subdev
from vdlg_lvds.ioctl import *

# Main lvds serial object to do serial communication to send Visca command and get response.
from vdlg_lvds.serial import LvdsSerial

import fcntl
import glob
import time

# timeout is 1 sec.
TIMEOUT = 1000
# timeout in seconds using float
TIMEOUT_SEC = 5.0

# 3 dict of visca inquiry, visca commands, and visca zoom table.

visca_inquiry = {"camera_info" : "81090002FF", "camera_id" : "81090422FF",  
    "zoom_pos" : "81090447FF", "zoom_preset" : "81090467FF",
	"ae_mode" : "81090439FF", "ae_level" : "8109044EFF", "wb_mode" : "81090435FF", "detail" : "81090442FF",
	"mirror" : "81090461FF", "flip" : "81090466FF" 
	}

visca_commands = {"ae_up" : "8101040E02FF", "ae_down" : "8101040E03FF", 
	"wb_preset0" : "8101043500FF", "wb_preset1" : "8101043501FF", "wb_preset2" : "8101043502FF", 
	"wb_preset3" : "8101043503FF", "wb_preset4" : "8101043504FF", "wb_preset5" : "8101043505FF", 
	"detail_up" : "8101040202FF", "detail_down" : "8101040203FF",
	"gain_reset" : "8101040C00FF", "bright_reset" : "8101040D00FF", 
	"mirror_on" : "8101046102FF", "mirror_off" : "8101046103FF", 
	"flip_on" : "8101046602FF", "flip_off" : "8101046603FF", 
	"ir_on" : "8101040102FF", "ir_off" : "8101040103FF", 
	"zoom_direct" : "810104470p0q0r0sFF",
	"zoom_set0" : "810104670100FF", "zoom_set1" : "810104670101FF", "zoom_set2" : "810104670102FF", "zoom_set3" : "810104670103FF", "zoom_set4" : "810104670104FF", 
	"zoom_run0" : "810104670200FF", "zoom_run1" : "810104670201FF", "zoom_run2" : "810104670202FF", "zoom_run3" : "810104670203FF", "zoom_run4" : "810104670204FF",
	"zoom_clear": "81010467030FFF"
	}

visca_zoom_table = { "1" : "0000", "2" : "1816", "3": "240B", "4": "2BC7", "5": "31AB", "6": "363D", "7": "39B6", "8": "3C65", "9": "3E81", "10": "4000" }


# Zoom direct by scale to match zoom table.
# Need to replace 0p0q0r0s using strings from zoom table
# zoompqrs = 810104470p0q0r0sFF.
# scale is 1,2,3,...,10.
# zoom_pos_inq = zoom_pos inquiry string
# check_pos = True to use zoom_pos inquiry to check current position util it matches the set position.
# check_pos = False to return immediately.
def visca_zoom_scale(lvds_serial_device, zoom_pqrs, scale, zoom_table, zoom_pos_inq, check_pos = False):
    zoom_pos = zoom_table[str(scale)]
    zoom_8char = "0" + zoom_pos[0] + "0" + zoom_pos[1] + "0" + zoom_pos[2] + "0" + zoom_pos[3]
    n = len("81010447")
    zoom_cmd = zoom_pqrs[0:n] + zoom_8char + "FF"

    # set zoom scale command
    data = bytearray.fromhex(zoom_cmd)
    response_data = lvds_serial_device.transceive(data, start_wait_ms=TIMEOUT)
    response_hex = response_data.hex()

    print("scale = ", scale, ": ", zoom_cmd, " => ", response_hex)

    if not check_pos:
        return 0

    # Call zoom_pos
    nchecks = 0
    start_time = time.monotonic()
    while time.monotonic() < start_time + TIMEOUT_SEC:
        # get zoom scale command
        data = bytearray.fromhex(zoom_pos_inq)
        response_data = lvds_serial_device.transceive(data, start_wait_ms=TIMEOUT)
        response_hex = response_data.hex()

        nchecks +=1
        # should be in format y0500p0q0r0sFF
        if len(response_hex) == len("y0500p0q0r0sFF"):
            current_8char = response_hex[4:12]
            # print(current_8char)
            # Current position string matches input cmd string. => Done.
            if current_8char.casefold() == zoom_8char.casefold():
                return nchecks
        # time.sleep(0.05)

# Print zoom scale table (scale, hex string)
def print_zoom_scale_table():
    for k,v in visca_zoom_table.items():
        print("Zoom scale ", k, " hex =", v)

# Get current zoom scale of the camera.
def get_scale(serial_device):
    zoom_pos_inq = visca_inquiry["zoom_pos"]
    # get zoom scale command
    data = bytearray.fromhex(zoom_pos_inq)
    response_data = serial_device.transceive(data, start_wait_ms=TIMEOUT)
    response_hex = response_data.hex()

    if len(response_hex) == len("y0500p0q0r0sFF"):
        current_8char = response_hex[4:12]
        pos_4char = current_8char[1] + current_8char[3] + current_8char[5] + current_8char[7]

        # look for match in zoom scale table
        for k,v in visca_zoom_table.items():
            if pos_4char == v.casefold():
                print("get zoom scale = ", pos_4char, " scale = ", k)
    else:
        print("get zoom scale error")

# Set zoom scale of the camera and optional call get scale to check until the position matches.
# Print number of checks to match.
def set_scale(serial_device, scale, check_pos=False):

    zoom_pqrs = visca_commands["zoom_direct"]
    zoom_pos_inq = visca_inquiry["zoom_pos"]

    res = visca_zoom_scale(serial_device, zoom_pqrs, scale, visca_zoom_table, zoom_pos_inq, check_pos)
    print("nchecks = ", res)


def main():
    parser = argparse.ArgumentParser(description="Get / Set an LVDS ZoomBlock Camera Zoom Scale")
    parser.add_argument("-d", "--dev", type=str, default="/dev/video0", help="Camera Device path, /dev/video0 or /dev/video1, etc.")
    parser.add_argument("-g", "--get", action="store_true", help="Get current zoom scale.")
    parser.add_argument("-s", "--scale", type=int, help="Zoom scale between 1 to 10.")
    parser.add_argument("-c", "--check", action="store_true", help="Check scale position after set.")
    parser.add_argument("-p", "--print", action="store_true", help="Print zoom scale table.")

    args = parser.parse_args()

    lvds_devs = device_to_subdev(args.dev)
    if (lvds_devs is None) or ("subdev" not in lvds_devs):
        print("Cannot find lvds device: ", args.dev)
        return 1

    print(args.dev, " => ", lvds_devs)

    serial_device = LvdsSerial(lvds_devs)

    if args.print:
        print_zoom_scale_table()

    if args.get:
        get_scale(serial_device)

    if args.scale is not None:
        scale = 1 if args.scale <=1 else (10 if args.scale >=10 else args.scale) 
        set_scale(serial_device, scale, args.check)

if __name__ == "__main__":
    main()
