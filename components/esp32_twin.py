"""Streamlit panels for the evidence-backed classic ESP32 twin."""

from __future__ import annotations

from dataclasses import asdict
import html

import streamlit as st

from components.board import render_board
from services.esp_emu import emulator_launch_info
from spectra.twin.boot import BOOT_SEQUENCE
from spectra.twin.capabilities import load_capability_matrix
from spectra.twin.evidence import EvidenceKind
from spectra.twin.gpio import GPIOConfigurationError, configure_pin
from spectra.twin.sensors import SensorInterface, build_sensor_trace
from spectra.twin.state import TwinState, create_initial_twin_state


def _state() -> TwinState:
    value = st.session_state.get("esp32_twin_state")
    if not isinstance(value, TwinState):
        value = create_initial_twin_state()
        st.session_state["esp32_twin_state"] = value
    return value


def _text(value: object) -> str:
    return html.escape(str(value), quote=True)


def _evidence_tag(kinds: tuple[EvidenceKind, ...]) -> str:
    return " + ".join(kind.value for kind in kinds)


def render_execution_mode_selector() -> str:
    """Expose the four execution modes while leaving the top-level views intact."""
    options = (
        "SECURITY SIMULATION",
        "ESP32 BEHAVIORAL TWIN",
        "FIRMWARE EMULATION",
        "LIVE HARDWARE",
    )
    if st.session_state.get("execution_mode") not in options:
        st.session_state["execution_mode"] = options[0]
    st.radio(
        "Execution mode",
        options,
        horizontal=True,
        key="execution_mode",
    )
    st.caption("Each mode has a separate source of state. Mode output is labeled with its evidence and boundary.")
    return st.session_state.execution_mode


def render_behavioral_twin() -> None:
    twin = _state()
    matrix = load_capability_matrix()
    st.markdown(
        '<div class="twin-boundary"><strong>Behavioral twin</strong> · documented and inferred software state only. '
        'No physical GPIO, sensor, RF, or runtime register values are read here.</div>',
        unsafe_allow_html=True,
    )

    board_col, detail_col = st.columns([1.15, 1], gap="medium", vertical_alignment="top")
    pin_numbers = sorted(twin.gpios)
    pin_options = [f"GPIO{number}" for number in pin_numbers]
    if st.session_state.get("twin_selected_pin") not in pin_options:
        st.session_state["twin_selected_pin"] = "GPIO23"
    with board_col:
        with st.container(border=True, key="twin_board_panel"):
            st.markdown('<div class="panel-title"><h2>Classic ESP32 pin map</h2><span>WROOM-style reference</span></div>', unsafe_allow_html=True)
            display_state = {
                f"GPIO{number}": {
                    "mode": pin.direction,
                    "state": pin.level,
                    "connected_to": pin.matrix_route,
                    "security_state": "MODEL ONLY",
                }
                for number, pin in twin.gpios.items()
            }
            clicked = render_board(
                selected=st.session_state.twin_selected_pin,
                active_path=[],
                pin_states=display_state,
                height=500,
            )
            if clicked in pin_options:
                st.session_state.twin_selected_pin = clicked
            st.caption("Representative pin map. Confirm the exact module and board revision before wiring.")

    with detail_col:
        with st.container(border=True, key="twin_pin_detail_panel"):
            st.markdown('<div class="panel-title"><h2>GPIO state</h2><span>Behavioral model</span></div>', unsafe_allow_html=True)
            feedback = st.session_state.pop("twin_gpio_feedback", None)
            if isinstance(feedback, dict):
                for warning in feedback.get("warnings", []):
                    st.warning(warning)
                st.success(feedback.get("message", "Modeled state updated."))
            selected_pin = st.selectbox("Inspect GPIO", pin_options, key="twin_selected_pin")
            number = int(selected_pin.removeprefix("GPIO"))
            pin = twin.gpios[number]
            st.markdown(
                f'<div class="twin-gpio-title">GPIO{number}</div>'
                f'<div class="twin-detail-grid">'
                f'<span>Direction</span><strong>{_text(pin.direction)}</strong>'
                f'<span>Level</span><strong>{_text(pin.level)}</strong>'
                f'<span>IO MUX</span><strong>{_text(pin.iomux_function)}</strong>'
                f'<span>Matrix route</span><strong>{_text(pin.matrix_route)}</strong>'
                f'<span>Pull-up/down</span><strong>{_text(pin.pull)}</strong>'
                f'<span>Drive limits</span><strong>{_text(pin.drive_capability)}</strong>'
                f'<span>Interrupt</span><strong>{_text(pin.interrupt)}</strong>'
                f'<span>Connected part</span><strong>{_text(pin.connected_component)}</strong>'
                f'<span>Last transition</span><strong>{_text(pin.last_transition)}</strong>'
                f'<span>Owner or cause</span><strong>{_text(pin.owner)}</strong>'
                f'<span>Evidence</span><strong>{_text(_evidence_tag(pin.evidence))}</strong>'
                f'</div><p class="twin-note">{_text(pin.evidence[0].value)} · confidence { _text(pin.confidence) } · {_text(pin.source)}. {_text(pin.notes)}</p>',
                unsafe_allow_html=True,
            )
            with st.form("twin_gpio_configuration"):
                config_cols = st.columns(3)
                with config_cols[0]:
                    direction = st.selectbox("Modeled direction", ("INPUT", "OUTPUT"), key="twin_gpio_direction")
                with config_cols[1]:
                    level = st.selectbox("Modeled level", ("UNKNOWN", "LOW", "HIGH"), key="twin_gpio_level")
                with config_cols[2]:
                    pull = st.selectbox("Pull", ("DISABLED", "PULLUP", "PULLDOWN"), key="twin_gpio_pull")
                config_cols = st.columns([1, 1, 0.9])
                with config_cols[0]:
                    route = st.text_input("Matrix signal label", value="GPIO", max_chars=32, key="twin_gpio_route")
                with config_cols[1]:
                    interrupt = st.selectbox("Interrupt", ("DISABLED", "RISING", "FALLING", "ANY_EDGE"), key="twin_gpio_interrupt")
                with config_cols[2]:
                    submitted = st.form_submit_button("Apply model", key="twin_gpio_apply", width="stretch")
                config_cols = st.columns(2)
                with config_cols[0]:
                    connected_component = st.text_input("Virtual component", value="Unconnected", max_chars=48, key="twin_gpio_component")
                with config_cols[1]:
                    owner = st.text_input("Owner or cause", value="SPECTRA session action", max_chars=48, key="twin_gpio_owner")
            if submitted:
                try:
                    updated, warnings = configure_pin(
                        number=number,
                        direction=direction,
                        level=level,
                        matrix_route=route.strip() or "GPIO",
                        pull=pull,
                        interrupt=interrupt,
                        connected_component=connected_component.strip() or "Unconnected",
                        owner=owner.strip() or "SPECTRA session action",
                        previous_level=pin.level,
                        transition_index=int(st.session_state.get("twin_transition_index", 0)),
                    )
                except GPIOConfigurationError as error:
                    st.error(str(error))
                else:
                    twin.gpios[number] = updated
                    st.session_state["twin_transition_index"] = int(st.session_state.get("twin_transition_index", 0)) + 1
                    st.session_state["twin_gpio_feedback"] = {
                        "warnings": warnings,
                        "message": "Modeled GPIO state updated for this session. No hardware was changed.",
                    }
                    st.rerun()
            if number in twin.boot_straps:
                strap = twin.boot_straps[number]
                st.warning(f"Boot strap GPIO{number}: {strap.value}. A modeled runtime level does not change or measure the reset-time strap value.")

    with st.container(border=True, key="twin_boot_panel"):
        st.markdown('<div class="panel-title"><h2>Expected boot sequence</h2><span>DOCUMENTED · not observed</span></div>', unsafe_allow_html=True)
        boot_col, timeline_col = st.columns([0.8, 1.7], gap="medium", vertical_alignment="center")
        with boot_col:
            st.write(f"Current model stage: **{twin.boot.stage.value}**")
            st.caption(f"Reset reason: {twin.boot.reset_reason}")
            action_col, reset_col = st.columns(2)
            with action_col:
                if st.button("Advance stage", key="twin_boot_advance"):
                    twin.boot.advance()
            with reset_col:
                if st.button("Reset twin", key="twin_boot_reset"):
                    twin.boot.reset("Twin reset requested")
        with timeline_col:
            completed = {event.stage for event in twin.boot.events}
            labels = [f"{'●' if stage in completed else '○'} {stage.value}" for stage in BOOT_SEQUENCE]
            st.markdown("<div class=\"twin-timeline\">" + "<br>".join(_text(label) for label in labels) + "</div>", unsafe_allow_html=True)
        current_event = twin.boot.events[-1]
        st.caption(f"{current_event.evidence.value} · confidence {current_event.confidence} · {current_event.source}. The sequence distinguishes mask ROM from the configurable ESP-IDF second-stage bootloader. Stepping changes this session model only.")

    capability_col, runtime_col = st.columns([1.25, 1], gap="medium", vertical_alignment="top")
    with capability_col:
        with st.container(border=True, key="twin_peripheral_panel"):
            st.markdown('<div class="panel-title"><h2>Peripheral capability</h2><span>Shared machine-readable matrix</span></div>', unsafe_allow_html=True)
            capabilities = matrix["capabilities"]
            capability_ids = [item["id"] for item in capabilities]
            if st.session_state.get("twin_capability") not in capability_ids:
                st.session_state["twin_capability"] = capability_ids[0]
            selected_id = st.selectbox(
                "Select a subsystem",
                capability_ids,
                format_func=lambda value: next(item["label"] for item in capabilities if item["id"] == value),
                key="twin_capability",
            )
            capability = next(item for item in capabilities if item["id"] == selected_id)
            source_index = {source["id"]: source for source in matrix["sources"]}
            st.markdown(
                f'<div class="twin-detail-grid">'
                f'<span>ESP-EMU</span><strong>{_text(capability["esp_emulator"])}</strong>'
                f'<span>SPECTRA model</span><strong>{_text(capability["spectra_support"])}</strong>'
                f'<span>ESP-IDF source</span><strong>{_text(capability["idf_source"])}</strong>'
                f'<span>Driver visibility</span><strong>{_text(capability["driver_visibility"])}</strong>'
                f'<span>Register visibility</span><strong>{_text(capability["register_visibility"])}</strong>'
                f'</div><p class="twin-note">{_text(capability["blind_spots"])}</p>',
                unsafe_allow_html=True,
            )
            st.caption(f"Confidence: {capability['confidence']}. Current model state: {capability['current_modeled_state']}")
            st.caption(f"Proprietary or unknown internals: {capability['proprietary_internals']}")
            source_links = [
                f"[{_text(source_index[source_id]['title'])}]({source_index[source_id]['url']})"
                for source_id in capability["source_refs"]
            ]
            st.markdown("Sources: " + " · ".join(source_links))
    with runtime_col:
        with st.container(border=True, key="twin_runtime_panel"):
            st.markdown('<div class="panel-title"><h2>CPU, memory, and RTOS</h2><span>Runtime values unavailable</span></div>', unsafe_allow_html=True)
            for core in twin.cpu_cores:
                st.write(f"**{core.value}**")
                st.caption(f"{_evidence_tag(core.evidence)} · confidence {core.confidence} · {core.source}. {core.notes}")
            st.write(f"**{twin.task_state.value}**")
            st.write(f"**{twin.heap_state.value}**")
            st.write("Memory regions: " + ", ".join(twin.memory_map.value))
            st.caption(f"{_evidence_tag(twin.memory_map.evidence)} · confidence {twin.memory_map.confidence} · {twin.memory_map.source}. {twin.memory_map.notes}")
            st.write(f"Microarchitecture: **{twin.microarchitecture.value}**")
            st.caption(f"{_evidence_tag(twin.microarchitecture.evidence)} · confidence {twin.microarchitecture.confidence} · {twin.microarchitecture.source}. {twin.microarchitecture.notes}")

    with st.container(border=True, key="twin_board_state_panel"):
        st.markdown('<div class="panel-title"><h2>Board, reset, straps, and flash</h2><span>Target configuration</span></div>', unsafe_allow_html=True)
        board_columns = st.columns([1, 1, 1.3, 1.2], gap="medium")
        board_values = (
            ("Target", twin.chip),
            ("Power", twin.board_power),
            ("EN", twin.en_state),
            ("Firmware", twin.firmware_identity),
        )
        for column, (label, value) in zip(board_columns, board_values):
            with column:
                st.write(f"**{label}**")
                st.write(value.value)
                st.caption(_evidence_tag(value.evidence))
        st.write(f"**On-module SPI flash** · {twin.spi_flash.value}")
        st.caption(f"{_evidence_tag(twin.spi_flash.evidence)} · {twin.spi_flash.notes}")
        strap_summary = " · ".join(f"GPIO{number}: {item.value}" for number, item in twin.boot_straps.items())
        st.write(f"**Reset-time boot straps** · {strap_summary}")
        st.caption("Strap reset behavior is documented, but no physical reset-time pin levels were observed.")

    with st.container(border=True, key="twin_sensor_path_panel"):
        st.markdown('<div class="panel-title"><h2>Virtual sensor path</h2><span>Annotated model only</span></div>', unsafe_allow_html=True)
        with st.form("twin_sensor_attachment"):
            form_cols = st.columns([1.1, 1.4, 0.65, 1.0, 1.2])
            with form_cols[0]:
                interface = st.selectbox("Interface", list(SensorInterface), format_func=lambda value: value.value)
            with form_cols[1]:
                sensor_name = st.text_input("Virtual sensor", value=f"Generic {interface.value} sensor")
            with form_cols[2]:
                sensor_pin = st.selectbox("GPIO", pin_numbers, index=pin_numbers.index(21))
            with form_cols[3]:
                peripheral = st.text_input("Peripheral", value=f"{interface.value}0")
            with form_cols[4]:
                task_name = st.text_input("Task annotation", value="sensor_task")
            submitted = st.form_submit_button("Attach virtual sensor", key="twin_sensor_attach")
        if submitted:
            trace = build_sensor_trace(
                interface=interface,
                sensor_name=sensor_name.strip() or f"Generic {interface.value} sensor",
                pin=int(sensor_pin),
                peripheral=peripheral.strip() or f"{interface.value}0",
                task_name=task_name.strip() or "Unspecified task",
            )
            st.session_state["twin_sensor_trace"] = [asdict(step) for step in trace]
        trace = st.session_state.get("twin_sensor_trace")
        if not trace:
            st.info("No virtual sensor attached. Select an interface and GPIO above, then attach it to render an annotated model path.")
        else:
            path_items = []
            for index, step in enumerate(trace, start=1):
                label = _text(step["label"])
                value = _text(step["value"])
                evidence = _text(" + ".join(kind.value if isinstance(kind, EvidenceKind) else str(kind) for kind in step["evidence"]))
                path_items.append(
                    f'<div class="twin-path-step"><small class="twin-path-index">STEP {index:02}</small>'
                    f'<strong>{label}</strong><span>{value}</span><small class="twin-path-evidence">{evidence}</small></div>'
                )
            st.markdown('<div class="twin-path" aria-label="Sensor path, ordered by step number">' + "".join(path_items) + '</div>', unsafe_allow_html=True)
            st.caption("Read left to right, then down. Downstream ISR, task, application, and network causality is INFERRED unless an execution trace verifies it.")

    with st.container(border=True, key="twin_network_panel"):
        st.markdown('<div class="panel-title"><h2>Network path and knowledge boundary</h2><span>Classic ESP32</span></div>', unsafe_allow_html=True)
        network_steps = []
        for layer in twin.network_path:
            network_steps.append(f'<div class="twin-network-layer"><strong>{_text(layer.name)}</strong><span>{_text(layer.status)}</span><small>{_text(layer.evidence.value)} · {_text(layer.confidence)}</small><p>{_text(layer.note)}</p><p class="twin-source">{_text(layer.source)}</p></div>')
        st.markdown('<div class="twin-network-grid">' + "".join(network_steps) + '</div>', unsafe_allow_html=True)

    st.caption("No modeled GPIO, boot stage, CPU state, heap value, task state, network event, or sensor reading is labeled MEASURED.")


def render_firmware_emulation() -> None:
    launch = emulator_launch_info()
    st.markdown(
        '<div class="twin-boundary"><strong>Official Espressif ESP-EMU</strong> · firmware execution happens inside the browser tab. '
        'Firmware images stay in that tab. SPECTRA cannot read the cross-origin emulator console, register panel, or peripheral state.</div>',
        unsafe_allow_html=True,
    )
    st.write("Select the classic **ESP32** chip in ESP-EMU, then load a merged ESP-IDF flash image and press Run. The emulator provides its own UART console and runtime dashboard.")
    st.warning("Network relay is optional and stays disconnected by default. Connecting a relay can give emulated firmware access to host or network services. Use only a trusted firmware image and an isolated, authorized lab.")
    st.iframe(launch.url, height=850)
    st.link_button("Open official ESP-EMU", launch.fallback_url, type="secondary")
    st.caption("ESP-EMU support is peripheral-specific. See the matrix for emulated, partial, and unsupported areas. This page does not scrape or ingest emulator state.")
