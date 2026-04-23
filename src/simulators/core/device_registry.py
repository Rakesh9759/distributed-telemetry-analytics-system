import random
from dataclasses import dataclass
from typing import Dict, List

from simulators.quality.dq_profile import make_uuid, random_location


DEVICE_CONSTRAINTS = {
    "iphone": {
        "network_types": ["wifi", "5g", "lte"],
        "apps": [
            "YouTube",
            "Safari",
            "Maps",
            "Music",
            "Mail",
            "Photos",
            "FaceTime",
            "Instagram",
            "App Store",
        ],
        "can_purchase": True,
        "memory_total_mb": 6144,
        "cpu_scale": 1.0,
    },
    "ipad": {
        "network_types": ["wifi", "5g", "lte"],
        "apps": [
            "Safari",
            "YouTube",
            "GarageBand",
            "Keynote",
            "Photos",
            "Mail",
            "FaceTime",
            "Books",
            "App Store",
        ],
        "can_purchase": True,
        "memory_total_mb": 8192,
        "cpu_scale": 1.2,
    },
    "mac": {
        "network_types": ["wifi", "ethernet"],
        "apps": ["Safari", "Mail", "Slack", "Xcode", "Photos", "Music", "FaceTime", "Terminal"],
        "can_purchase": True,
        "memory_total_mb": 16384,
        "cpu_scale": 1.5,
    },
    "watch": {
        "network_types": ["wifi", "lte"],
        "apps": ["Fitness", "Maps", "Music", "Heart Rate", "Messages"],
        "can_purchase": False,
        "memory_total_mb": 1024,
        "cpu_scale": 0.5,
    },
}

BATTERY_DESIGN_MAH = {
    "iphone": 3279,
    "ipad": 7606,
    "mac": 6667,
    "watch": 308,
}

MEMORY_TOTAL_MB = {k: v["memory_total_mb"] for k, v in DEVICE_CONSTRAINTS.items()}


@dataclass
class Device:
    device_id: str
    user_id: str
    device_type: str
    model: str
    os_family: str
    os_version: str
    city: str
    country: str
    country_code: str
    release_year: int


class DeviceRegistry:
    def __init__(self, num_users: int = 20, max_devices_per_user: int = 3) -> None:
        self.devices: List[Device] = []
        self.device_by_id: Dict[str, Device] = {}
        self.all_models: List[str] = []
        self._build_registry(num_users, max_devices_per_user)

    def _build_registry(self, num_users: int, max_devices_per_user: int) -> None:
        model_catalog = {
            "iphone": [
                ("iPhone 14", "iOS", "17.6", 2022),
                ("iPhone 15", "iOS", "18.0", 2023),
                ("iPhone 15 Pro", "iOS", "18.1", 2023),
            ],
            "ipad": [
                ("iPad Air M1", "iPadOS", "17.6", 2022),
                ("iPad Pro M2", "iPadOS", "17.6", 2022),
                ("iPad Air M2", "iPadOS", "18.0", 2024),
                ("iPad Pro M4", "iPadOS", "18.1", 2024),
            ],
            "mac": [
                ("MacBook Air M2", "macOS", "15.0", 2022),
                ("MacBook Pro M3", "macOS", "15.1", 2023),
                ("iMac M3", "macOS", "15.1", 2023),
            ],
            "watch": [
                ("Apple Watch Series 8", "watchOS", "11.0", 2022),
                ("Apple Watch Series 9", "watchOS", "11.1", 2023),
                ("Apple Watch Ultra 2", "watchOS", "11.1", 2023),
            ],
        }
        all_types = list(model_catalog.keys())

        for i in range(1, num_users + 1):
            user_id = f"user_{i:03d}"
            for device_type in random.sample(all_types, k=random.randint(1, max_devices_per_user)):
                model, os_family, os_version, release_year = random.choice(model_catalog[device_type])
                city, country, country_code = random_location()
                device = Device(
                    device_id=make_uuid("dev"),
                    user_id=user_id,
                    device_type=device_type,
                    model=model,
                    os_family=os_family,
                    os_version=os_version,
                    city=city,
                    country=country,
                    country_code=country_code,
                    release_year=release_year,
                )
                self.devices.append(device)
                self.device_by_id[device.device_id] = device

        self.all_models = sorted({d.model for d in self.devices})

    def random_device(self) -> Device:
        return random.choice(self.devices)
