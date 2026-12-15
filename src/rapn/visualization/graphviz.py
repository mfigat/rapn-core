import ast  # for parsing guard expressions if needed
import os

from graphviz import Digraph

from ..model import RESOURCE_ERROR

enabled_color = "#2e8b57"
active_color = "#666666"


def ensure_complete_marking_from_yaml(data: dict):
    all_places = set(data.get("marking", {}).keys())
    for t in data.get("transitions", []):
        all_places.update(t.get("input_arcs", {}).keys())
        all_places.update(t.get("output_arcs", {}).keys())
        all_places.update(t.get("inhibitor_arcs", {}).keys())
        all_places.update(t.get("resource_rates", {}).keys())
    for place in all_places:
        if place not in data["marking"]:
            data["marking"][place] = 0


def adjust_graph_layout(
    dot: Digraph,
    compact: bool = True,
    ranksep: float = 0.5,
    nodesep: float = 0.3,
):
    if compact:
        dot.attr(splines="spline")
        dot.attr(overlap="false")
        dot.attr(sep="+4pt")
        dot.attr(pad="2pt")
        dot.attr(ranksep=str(ranksep))
        dot.attr(nodesep=str(nodesep))
    return dot


def extract_names_from_expr(expr: str) -> set[str]:
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        return set()

    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
    return names


def extract_read_places_for_transition(t, marking: dict) -> set[str]:
    read_places = set()

    guard = getattr(t, "guard", None)
    if guard is not None and guard.strip():
        read_places.update(
            name
            for name in extract_names_from_expr(guard)
            if name
            in marking  # generator expression to filter only names that are actually places in the marking
        )

    action_updates = getattr(t, "action_updates", None) or {}
    for expr in action_updates.values():
        if expr is None:
            continue

        read_places.update(name for name in extract_names_from_expr(str(expr)) if name in marking)

    return read_places


def visualize_petri_net_from_dict(
    marking,
    transitions,
    active_transitions=None,
    active_transition_times=None,
    enabled_transitions=None,
    output_path="petri_net_diagram",
    output_format="svg",
    step=None,
    view=False,
    value_dpi=100,
    sim_time=None,
    show_resources=True,
    show_resource_error=True,
    show_info_about_activated_transitions=False,
    show_guards=False,
    show_read_arcs=False,
    show_actions=False,
    show_rates=False,
    show_limits=False,
    show_priorities=False,
    show_probabilities=False,
    show_inhibitor_arcs=True,
    hide_disconnected_places=False,
):
    if isinstance(transitions, dict):
        transition_list = list(transitions.values())
    else:
        transition_list = list(transitions)

    # normalize inputs
    if active_transitions is None:
        active_transitions = {}
    elif isinstance(active_transitions, list):
        # fallback: convert list of active transition objects/names to counts
        counts = {}
        for item in active_transitions:
            name = getattr(item, "name", item)
            counts[name] = counts.get(name, 0) + 1
        active_transitions = counts

    if active_transition_times is None:
        active_transition_times = {}

    if enabled_transitions is None:
        enabled_transitions = set()
    else:
        enabled_transitions = set(enabled_transitions)

    output_path = str(output_path)

    dot = Digraph(comment="Petri Net")
    adjust_graph_layout(dot, compact=False, ranksep=0.2, nodesep=0.2)

    if sim_time is not None:
        step_str = "N/A" if step is None else f"{step:03d}"
        time_str = f"{sim_time:.1f}s"
        dot.attr(label=f"Simulation Time: {time_str}, step={step_str}")
        dot.attr(labelloc="t", labeljust="r", fontsize="16", fontcolor="gray25")

    dot.attr(rankdir="LR", colorscheme="x11")

    resource_places = set()
    for t in transition_list:
        resource_places.update(t.resource_rates.keys())

    ###################################
    # Filter out isolated places if requested
    connected_places = set()

    for t in transition_list:
        connected_places.update(t.input_arcs.keys())
        connected_places.update(t.output_arcs.keys())
        connected_places.update(t.inhibitor_arcs.keys())
        connected_places.update(t.resource_rates.keys())

        # places that are updated by actions
        connected_places.update((t.action_updates or {}).keys())

        # places that are read (guard + action expressions)
        if show_read_arcs:
            connected_places.update(extract_read_places_for_transition(t, marking))

    ###################################

    # 1. Places
    for place, tokens in marking.items():
        if hide_disconnected_places and place not in connected_places:
            continue

        if not show_resources and place in resource_places:
            continue

        if not show_resource_error and place == RESOURCE_ERROR:
            continue

        label = f"{place}\n({tokens:.3f})"

        if place == RESOURCE_ERROR:
            dot.node(
                place,
                shape="circle",
                label=label,
                color="red3",
                style="filled",
                fillcolor="mistyrose",
                margin="0.025,0.025",
            )
        elif place in resource_places:
            dot.node(
                place,
                shape="circle",
                label=label,
                color="green4",
                style="filled",
                fillcolor="palegreen",
                margin="0.025,0.025",
            )
        else:
            fillcolor = "#666666" if tokens > 0 else "white"
            fontcolor = "white" if tokens > 0 else "black"
            dot.node(
                place,
                shape="circle",
                label=label,
                style="filled",
                fillcolor=fillcolor,
                fontcolor=fontcolor,
            )

    # 2. Transitions
    for t in transition_list:
        active_count = active_transitions.get(t.name, 0)
        is_active = active_count > 0
        is_enabled = t.name in enabled_transitions

        fillcolor = active_color if is_active else enabled_color if is_enabled else "white"
        fontcolor = "white" if is_active or is_enabled else "black"

        label = f"{t.name}"

        extra_lines = []

        if is_active:
            times = active_transition_times.get(t.name, [])
            label = f"{t.name} ({len(times)})"
            if show_info_about_activated_transitions and times:
                time_info = ", ".join(f"{time:.1f}s" for time in times)
                extra_lines.append(f"[{time_info}]")
        elif show_info_about_activated_transitions:
            extra_lines.append(f"[{t.duration:.1f}s]")

        if show_priorities:
            extra_lines.append(f"prio={t.priority}")

        if show_probabilities:
            extra_lines.append(f"p={t.fire_probability:.2f}")

        if extra_lines:
            label += "\n" + "\n".join(extra_lines)

        dot.node(
            t.name,
            shape="box",
            style="filled",
            fillcolor=fillcolor,
            fontcolor=fontcolor,
            label=label,
        )

        # Draw input arcs:
        for place, weight in t.input_arcs.items():
            dot.edge(place, t.name, label=str(weight))

        # Draw output arcs:
        for place, weight in t.output_arcs.items():
            if place == RESOURCE_ERROR:
                if show_resource_error:
                    dot.edge(t.name, place, label=str(weight), style="dashed", color="red")
            else:
                dot.edge(t.name, place, label=str(weight))

        # Draw fire failure output arcs:
        for place, weight in getattr(t, "fire_failure_output_arcs", {}).items():
            dot.edge(
                t.name,
                place,
                label=f"fire-fail:{weight}",
                style="dashed",
                color="orange",
                fontcolor="orange",
            )

        # Draw completion failure output arcs:
        for place, weight in getattr(t, "completion_failure_output_arcs", {}).items():
            dot.edge(
                t.name,
                place,
                label=f"completion-fail:{weight}",
                style="dashed",
                color="red",
                fontcolor="red",
            )

        # Draw inhibitor arcs:
        if show_inhibitor_arcs:
            for place, limit in t.inhibitor_arcs.items():
                dot.edge(
                    place,
                    t.name,
                    label=f"inh:{limit}",
                    style="dashed",
                    color="blue",
                    fontcolor="blue",
                    arrowhead="odot",
                )

        if show_read_arcs:
            read_places = extract_read_places_for_transition(t, marking)

            # Do not duplicate classical input arcs or inhibitor arcs.
            read_places -= set(t.input_arcs.keys())
            read_places -= set(t.inhibitor_arcs.keys())

            for place in sorted(read_places):
                if not show_resources and place in resource_places:
                    continue

                if not show_resource_error and place == RESOURCE_ERROR:
                    continue

                dot.edge(
                    place,
                    t.name,
                    color="gray60",
                    style="dotted",
                    arrowhead="none",
                )

        if show_resources:
            for resource, rate in t.resource_rates.items():
                if resource not in marking:
                    continue

                label_parts = []

                if show_rates:
                    label_parts.append(f"rate={rate:.2f}")

                limit = t.resource_limits.get(resource, None)
                if show_limits and limit is not None:
                    label_parts.append(f"[{limit[0]:.1f}, {limit[1]:.1f}]")

                edge_label = "\n".join(label_parts) if label_parts else ""

                if rate <= 0.0:
                    dot.edge(
                        resource,
                        t.name,
                        label=edge_label,
                        color="green4",
                        style="dashed",
                    )
                else:
                    dot.edge(
                        t.name,
                        resource,
                        label=edge_label,
                        color="green2",
                        style="dashed",
                    )

        if show_actions and t.action_updates:
            for place, _update in t.action_updates.items():
                dot.edge(
                    t.name,
                    place,
                    label="action_update",
                    color="purple",
                    style="dashed",
                )

        if show_guards and t.guard is not None and t.guard.strip() != "":
            dot.node(
                f"guard_{t.name}",
                shape="note",
                label=f"Guard:\n{t.guard}",
                fontsize="10",
                style="filled",
                fillcolor="lightyellow",
                fontcolor="black",
            )
            dot.edge(
                f"guard_{t.name}",
                t.name,
                style="dotted",
                color="black",
                arrowhead="none",
            )

        if show_actions and t.action_updates:
            dot.node(
                f"action_{t.name}",
                shape="note",
                label="Action Updates:\n"
                + "\n".join([f"{p}: {u}" for p, u in t.action_updates.items()]),
                fontsize="10",
                style="filled",
                fillcolor="lavender",
                fontcolor="black",
            )
            dot.edge(
                f"action_{t.name}",
                t.name,
                style="dotted",
                color="purple",
                arrowhead="none",
            )

    output_dir = os.path.dirname(output_path)
    if output_dir != "" and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    dot.render(output_path, format=output_format, cleanup=True)

    if view:
        dot.view()
