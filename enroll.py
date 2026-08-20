#!/usr/bin/env python3
import argparse
import time
from dataclasses import dataclass
from typing import Dict, List, Tuple

import requests


@dataclass
class EnrollmentConfig:
    login_url: str
    enroll_url: str
    username: str
    password: str
    class_ids: List[str]
    interval: float
    max_attempts: int
    timeout: int


def parse_args() -> EnrollmentConfig:
    parser = argparse.ArgumentParser(
        description="Rapid class enrollment helper for VNU portals."
    )
    parser.add_argument("--login-url", required=True, help="Login endpoint URL")
    parser.add_argument("--enroll-url", required=True, help="Enrollment endpoint URL")
    parser.add_argument("--username", required=True, help="Portal username")
    parser.add_argument("--password", required=True, help="Portal password")
    parser.add_argument(
        "--class-id",
        action="append",
        dest="class_ids",
        required=True,
        help="Class ID to enroll in (repeat flag for multiple classes)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0.3,
        help="Delay in seconds between retries (default: 0.3)",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=200,
        help="Maximum attempts per class (default: 200)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=8,
        help="Request timeout in seconds (default: 8)",
    )

    args = parser.parse_args()
    return EnrollmentConfig(
        login_url=args.login_url,
        enroll_url=args.enroll_url,
        username=args.username,
        ******
        class_ids=args.class_ids,
        interval=args.interval,
        max_attempts=args.max_attempts,
        timeout=args.timeout,
    )


def login(session: requests.Session, config: EnrollmentConfig) -> None:
    response = session.post(
        config.login_url,
        data={"username": config.username, "password": config.password},
        timeout=config.timeout,
    )
    response.raise_for_status()


def try_enroll(
    session: requests.Session, config: EnrollmentConfig, class_id: str
) -> Tuple[bool, str]:
    response = session.post(
        config.enroll_url, data={"class_id": class_id}, timeout=config.timeout
    )
    response.raise_for_status()

    body = response.text.lower()
    success_markers = ("success", "enrolled", "registered")
    if any(marker in body for marker in success_markers):
        return True, "enrollment successful"
    return False, "request accepted but not successful yet"


def enroll_until_success(
    session: requests.Session, config: EnrollmentConfig
) -> Dict[str, str]:
    results: Dict[str, str] = {}

    for class_id in config.class_ids:
        status = "failed: max attempts reached"
        for attempt in range(1, config.max_attempts + 1):
            try:
                success, message = try_enroll(session, config, class_id)
                print(f"[{class_id}] attempt {attempt}: {message}")
                if success:
                    status = f"success in {attempt} attempts"
                    break
            except requests.RequestException as exc:
                print(f"[{class_id}] attempt {attempt}: error: {exc}")

            time.sleep(config.interval)

        results[class_id] = status

    return results


def main() -> None:
    config = parse_args()
    with requests.Session() as session:
        login(session, config)
        summary = enroll_until_success(session, config)

    print("\nSummary")
    for class_id, result in summary.items():
        print(f"- {class_id}: {result}")


if __name__ == "__main__":
    main()
