"""
SYB01 协议示例：组帧、解析、自检
运行：python3 syb01_example.py
"""

import struct

# ---------------- 组帧 ----------------

def alarm_set(alarm_id: int, mask: int, hour: int, minute: int) -> bytes:
    """3201 新增/更新：id 02 00 mask(LE16) secs(LE32)"""
    assert 1 <= alarm_id <= 10
    secs = 3600 * hour + 60 * minute
    return bytes([alarm_id, 0x02, 0x00]) + struct.pack('<H', mask) + struct.pack('<I', secs)


def alarm_off(alarm_id: int) -> bytes:
    """3201 关闭单条：id 03 00 ×7"""
    return bytes([alarm_id, 0x03]) + b'\x00' * 7


def alarm_clear() -> bytes:
    """3201 清空全部：00 05 00 ×7"""
    return bytes([0x00, 0x05]) + b'\x00' * 7


def dnd_on(start_h: int, start_m: int, end_h: int, end_m: int) -> bytes:
    """3202 免打扰开：01 01 start(LE16) end(LE16) 00 00"""
    s = 60 * start_h + start_m
    e = 60 * end_h + end_m
    return bytes([0x01, 0x01]) + struct.pack('<H', s) + struct.pack('<H', e) + b'\x00\x00'


def dnd_off() -> bytes:
    """3202 免打扰关：01 00 + 6 个 0"""
    return bytes([0x01, 0x00]) + b'\x00' * 6


def interval_on(minutes: int, remain_secs: int) -> bytes:
    """3203 间隔提醒开：02 00 interval(1B) remain(LE16)"""
    assert 1 <= minutes <= 255
    return bytes([0x02, 0x00, minutes]) + struct.pack('<H', remain_secs)


def clock_time(hour: int, minute: int) -> bytes:
    """3107 校时：当天秒数 u32 LE"""
    return (3600 * hour + 60 * minute).to_bytes(4, 'little')


def world_time(unix_ts: int, tz: int) -> bytes:
    """3109 世界时间：unix + (tz-8)*3600 - 951840000"""
    v = unix_ts + (tz - 8) * 3600 - 951840000
    return (v & 0xFFFFFFFF).to_bytes(4, 'little')


# ---------------- 解析 ----------------

def parse_steps(payload: bytes):
    """3101：steps(u32 LE) + time(u32 LE)"""
    return struct.unpack('<II', payload[:8])


def parse_voltage(payload: bytes):
    """3103：空载 mV + 负载 mV"""
    return struct.unpack('<HH', payload[:4])


def parse_status(payload: bytes):
    """3300：byte0 为电量百分比，>30 判充足"""
    pct = payload[0]
    return {
        "percent": pct,
        "state": "电量充足" if pct > 30 else "电量低，请注意更换电池",
    }


def parse_history(payload: bytes):
    """3204：sid + start + end + steps"""
    return struct.unpack('<IIII', payload[:16])


# ---------------- 自检 ----------------

if __name__ == "__main__":
    # 周一至周五 06:30
    f = alarm_set(1, 0x03E0, 6, 30)
    assert f == bytes.fromhex('01 02 00 E0 03 68 5B 00 00'), f.hex()

    # 每天 22:15
    f = alarm_set(2, 0x0002, 22, 15)
    assert f == bytes.fromhex('02 02 00 02 00 E4 38 01 00'), f.hex()

    # 免打扰 23:30 - 06:00
    f = dnd_on(23, 30, 6, 0)
    assert f == bytes.fromhex('01 01 82 05 68 01 00 00'), f.hex()

    # 间隔提醒 60 分钟，剩余一整周期
    f = interval_on(60, 3600)
    assert f == bytes.fromhex('02 00 3C 10 0E'), f.hex()

    # 校时 14:05 → 50700
    assert clock_time(14, 5) == (50700).to_bytes(4, 'little')

    # 解析：3300 首字节 0x63 = 99%
    st = parse_status(bytes.fromhex('63 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00'))
    assert st["percent"] == 99 and st["state"] == "电量充足", st

    # 解析：3103 电压
    assert parse_voltage(bytes.fromhex('AC 0B 5D 0B')) == (2988, 2909)

    print("all checks passed")
    print("alarm:", alarm_set(1, 0x03E0, 6, 30).hex(' '))
    print("dnd  :", dnd_on(23, 30, 6, 0).hex(' '))
