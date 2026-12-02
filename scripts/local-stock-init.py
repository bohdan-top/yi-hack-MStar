"""Restrict the digest-verified y203c stock startup script when packing."""
from pathlib import Path
import re
import sys


def local_stock_init(stock):
    # The approved stock script has one updater followed by the hardware setup.
    stock, count = re.subn(
        r"(?ms)^if \[ -f /home/home_y203cm \]; then\n.*?(?=^if \[ -f /home/app/rsa_pub_dec \]; then\n)",
        "", stock,
    )
    if count != 1:
        raise ValueError("Unexpected y203c stock update block")
    factory = "\t/home/app/script/factory_test.sh\n"
    if stock.count(factory) != 1:
        raise ValueError("Unexpected y203c stock factory hook")
    stock = stock.replace(factory, "")
    # Drop the entire process startup tail, including its second factory check.
    hardware_end = "\tifconfig wlan0 up\n"
    if stock.count(hardware_end) != 1:
        raise ValueError("Unexpected y203c stock boot structure")
    hardware, tail = stock.split(hardware_end)
    if "\t./watch_process &" not in tail:
        raise ValueError("Unexpected y203c stock process startup")
    stock = hardware + hardware_end
    mount_start = "\tcheckdisk\n"
    mount_end = "\n\n#\trm /etc/resolv.conf"
    if stock.count(mount_start) != 1 or stock.count(mount_end) != 1:
        raise ValueError("Unexpected y203c stock SD mount")
    start = stock.index(mount_start)
    end = stock.index(mount_end, start)
    stock = stock[:start] + "\t/home/app/script/mount_sd.sh || exit 1" + stock[end:]
    return stock


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.write_text(local_stock_init(path.read_text()))
