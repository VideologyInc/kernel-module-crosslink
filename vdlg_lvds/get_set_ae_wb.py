#!/usr/bin/env python3

"""

File:   get_set_ae_wb.py

2026.1218.  Created to use Visca commands to get / set auto exposure / manual exposure and white balance related settings.
2026.1219.  Added 3 groups of settings get / set, ae, wb, and basic panel. 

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
	"ae_mode" : "81090439FF", "ae_level" : "8109044EFF", "gain" : "8109044CFF",
    "wb_mode" : "81090435FF", "red_gain" : "81090443FF", "blue_gain" : "81090444FF", 
    "bright" : "8109044DFF", "saturation" : "81090413FF", "gamma" : "8109045BFF",
    "detail" : "81090442FF",
	"mirror" : "81090461FF", "flip" : "81090466FF" 
	}

visca_commands = { "ae_mode" : "81010439FF", "ae_level" : "8101044E0000FF",
    "gain" : "8101044CFF",
    "ae_up" : "8101040E02FF", "ae_down" : "8101040E03FF", 
	"wb_preset" : "81010435FF", 
    "red_gain" : "810104430000FF", "blue_gain" : "810104440000FF",
    "bright" : "8101044D0000FF", "saturation" : "810104130000FF", 
    "gamma" : "8101045BFF", "detail" : "810104420000FF",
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


# Get AE or WB mode of the camera.
# inq_str = "ae_mode", "wb_mode", etc. as in above visca_inquiry dict
def get_inqiry(serial_device, inq_str):
    cmd = visca_inquiry[inq_str]

    # get inqiry command
    data = bytearray.fromhex(cmd)
    response_data = serial_device.transceive(data, start_wait_ms=TIMEOUT)
    response_hex = response_data.hex()

    return response_hex


# set command with value = pq.
# "ae_mode", pp = 00 (auto), 03 (manual), 0A (shutter), 0B (iris), 0D (brightness)
# "ae_level", 0p0q = 00 = -3.0, 08 = -1.0, 18 = 3.0
"""
 		(each increment = 0.25 real value, e.g.

		00 = -3.0, 01 = -2.75, 02 = -2.5, 03 = -2.25, 04 = -2.0,
		05 = -1.75, 06 = -1.5, 07 = -1.25, 08 = -1.0,
		09 = -0.75, 0A = -0.5, 0B = -0.25, 0C = 0.0,

		0D = 0.25, 0E = 0.5, 0F = 0.75, 10 = 1.0,
		11 = 1.25, 12 = 1.5, 13 = 1.75, 14 = 2.0,
"""
def set_command(serial_device, inq_str, value):

    cmd_novalue = visca_commands[inq_str]
    # add pp to cmd_novalue ending with FF
    cmd = cmd_novalue[:-2] + value + "FF" if value !="" else cmd_novalue

    data = bytearray.fromhex(cmd)
    response_data = serial_device.transceive(data, start_wait_ms=TIMEOUT)
    response_hex = response_data.hex()

    return response_hex


def main():
    parser = argparse.ArgumentParser(description="Get / Set AE / WB / Basic Settings of an LVDS ZoomBlock Camera")
    parser.add_argument("-d", "--dev", type=str, default="/dev/video0", help="Camera Device path, /dev/video0 or /dev/video1, etc.")

    # ae related settings
    parser.add_argument("-a", "--getae", action="store_true", help="Get Auto Exposure mode.")
    parser.add_argument("-s", "--setae", type=str, help="Set AE mode: 00 = auto, 03 = manual, 0A = shutter, 0B = iris, 0D = brightness")
    parser.add_argument("-l", "--level", type=str, help="Set AE level when ae mode = 00: 0000 = -3.0, 0108 = 3.0, 0008 = -1.0, 000C = 0.0, 0100 = 1.0, etc.")
    # parser.add_argument("-g", "--gain", action="store_true", help="Set exposure gain reset.")
    parser.add_argument("-u", "--up", action="store_true", help="Set exposure up")
    parser.add_argument("--down", action="store_true", help="Set exposure down")

    # wb related settings
    parser.add_argument("-w", "--getwb", action="store_true", help="Get Auto White Balance mode.")
    parser.add_argument("-p", "--preset", type=str, help="Set wb preset: 00, 01, 02, 03, 05")
    parser.add_argument("-r", "--rgain", type=str, help="Set wb red gain: 0000 to 0104")
    parser.add_argument("-b", "--bgain", type=str, help="Set wb blue gain: 0000 to 0104")

    # Basic settings
    # bright = 00 to 1B, chroma = 00 to 14, gamma = 0,1,2,3, detail = 00 to 0A
    parser.add_argument("--basic", action="store_true", help="Get Brightness, Chroma, Gamma and Detail Level.")

    parser.add_argument("--bright", type=str, help="Set Brightness Level: 0000 to 010B")
    parser.add_argument("-c", "--chroma", type=str, help="Set Chroma / Saturation Level: 0000 to 0104")
    parser.add_argument("-g", "--gamma", type=str, help="Set Gamma Level: 00 to 03")
    parser.add_argument("--detail", type=str, help="Set Detail Level: 0000 to 000A")

    args = parser.parse_args()

    lvds_devs = device_to_subdev(args.dev)
    if (lvds_devs is None) or ("subdev" not in lvds_devs):
        print("Cannot find lvds device: ", args.dev)
        return 1

    print(args.dev, " => ", lvds_devs)

    serial_device = LvdsSerial(lvds_devs)

    # AE related settings
    if args.setae:
        print("set ae mode = ", set_command(serial_device, "ae_mode", args.setae))

    if args.level:
        print("set ae level = ", set_command(serial_device, "ae_level", args.level))

    # if args.gain:
        # print("set gain reset = ", set_command(serial_device, "gain_reset", ""))
        # print("set gain = ", set_command(serial_device, "gain", args.gain))

    if args.up:
        print("set ae up = ", set_command(serial_device, "ae_up", ""))

    if args.down:
        print("set ae down = ", set_command(serial_device, "ae_down", ""))

    if args.getae:
        print("ae mode = ", get_inqiry(serial_device, "ae_mode"))
        print("ae level = ", get_inqiry(serial_device, "ae_level"))
        # print("gain = ", get_inqiry(serial_device, "gain"))

    # wb related settings
    if args.preset:
        print("wb preset = ", set_command(serial_device, "wb_preset", args.preset))

    if args.rgain:
        print("wb set red gain = ", set_command(serial_device, "red_gain", args.rgain))

    if args.bgain:
        print("wb set blue gain = ", set_command(serial_device, "blue_gain", args.bgain))

    if args.getwb:
        print("wb mode = ", get_inqiry(serial_device, "wb_mode"))
        print("wb red gain  = ", get_inqiry(serial_device, "red_gain"))
        print("wb blue gain = ", get_inqiry(serial_device, "blue_gain"))

    # Basic settings

    if args.bright:
        print("Set bright = ", set_command(serial_device, "bright", args.bright))

    if args.chroma:
        print("Set chroma = ", set_command(serial_device, "saturation", args.chroma))

    if args.gamma:
        print("Set gamma = ", set_command(serial_device, "gamma", args.gamma))

    if args.detail:
        print("Set detail = ", set_command(serial_device, "detail", args.detail))

    if args.basic:
        print("Brightness = ", get_inqiry(serial_device, "bright"))
        print("Saturation = ", get_inqiry(serial_device, "saturation"))
        print("Gamma = ", get_inqiry(serial_device, "gamma"))
        print("Detail = ", get_inqiry(serial_device, "detail"))

if __name__ == "__main__":
    main()
