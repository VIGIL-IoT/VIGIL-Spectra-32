"""Documented ESP-IDF network path with an explicit opaque radio boundary."""

from __future__ import annotations

from dataclasses import dataclass

from spectra.twin.evidence import EvidenceKind


@dataclass(frozen=True)
class NetworkLayer:
    name: str
    status: str
    evidence: EvidenceKind
    source: str
    confidence: str
    note: str


def classic_esp32_network_path() -> tuple[NetworkLayer, ...]:
    return (
        NetworkLayer("Application", "Firmware-defined", EvidenceKind.DOCUMENTED, "ESP-IDF application documentation", "medium", "HTTP, MQTT, or another application protocol is selected by firmware."),
        NetworkLayer("ESP-MQTT / HTTP client", "ESP-IDF component", EvidenceKind.SOURCE_VERIFIED, "ESP-IDF component source", "high", "Component behavior is inspectable in the ESP-IDF source tree used to build the firmware."),
        NetworkLayer("TLS", "Configuration dependent", EvidenceKind.DOCUMENTED, "ESP-TLS and component configuration documentation", "medium", "Present only when firmware configures TLS; SPECTRA does not infer a secure connection from a profile label."),
        NetworkLayer("Sockets", "ESP-IDF API", EvidenceKind.SOURCE_VERIFIED, "ESP-IDF socket and lwIP integration source", "high", "Application socket calls pass through ESP-IDF's network interface and lwIP integration."),
        NetworkLayer("lwIP", "Open source with Espressif changes", EvidenceKind.SOURCE_VERIFIED, "ESP-IDF lwIP guide", "high", "ESP-IDF uses esp-lwIP with modifications and additions to upstream lwIP."),
        NetworkLayer("esp_netif", "ESP-IDF network interface", EvidenceKind.DOCUMENTED, "ESP-NETIF programming guide", "high", "ESP-NETIF connects network interfaces to the TCP/IP stack."),
        NetworkLayer("Wi-Fi API", "ESP-IDF API", EvidenceKind.DOCUMENTED, "ESP-IDF Wi-Fi programming guide", "high", "Public Wi-Fi configuration and event APIs are documented."),
        NetworkLayer("MAC / PHY / RF", "Partially opaque", EvidenceKind.PROPRIETARY_UNKNOWN, "Espressif silicon and binary component boundary", "unknown", "Low-level radio implementation and physical RF behavior are not reproduced by this twin."),
    )
