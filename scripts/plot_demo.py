"""Plot actual run_demo MAT outputs; requires NumPy, SciPy and Matplotlib."""
import argparse
from pathlib import Path
import numpy as np
from scipy.io import loadmat
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D


COLORS = ['#0072b2', '#009e73', '#d55e00']
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'DejaVu Sans'],
                     'font.size': 10.5,
                     'svg.fonttype': 'none', 'svg.hashsalt': 'shuttle-bus-demo',
                     'axes.spines.top': False,
                     'axes.spines.right': False})


def save_figure(fig, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, facecolor='white', metadata={'Date': None})
    if output.suffix.lower() == '.svg':
        source = output.read_text(encoding='utf-8')
        output.write_text('\n'.join(line.rstrip() for line in source.splitlines()) + '\n',
                          encoding='utf-8')
    fig.savefig(output.with_suffix('.png'), facecolor='white', dpi=180)
    plt.close(fig)


def route_rows(routes, vehicle_count):
    """Retain a vehicle axis when SciPy squeezes a one-vehicle MAT cell."""
    if vehicle_count == 1:
        return [np.asarray(routes, dtype=int).ravel()]
    return [np.asarray(route, dtype=int).ravel() for route in routes]


def draw_routes(data, routes, score, title, output):
    """Draw one route plan at a size suitable for a README or a narrow screen."""
    xy = np.asarray(data['allLocation'])
    demand = int(data['demand'])
    depots = np.asarray(data['vhcdepot'], dtype=int).ravel()
    capacities = np.asarray(data['vhccapacity'], dtype=int).ravel()
    fig, ax = plt.subplots(figsize=(5.7, 6.15))
    fig.subplots_adjust(left=.12, right=.97, top=.85, bottom=.20)
    fig.text(.12, .965, title, fontsize=15, weight='bold', va='top', color='#182b3a')
    fig.text(.12, .915, f'Weighted score {score:.6f}  ·  lower is better',
             fontsize=10.5, color='#52616d')
    routes = route_rows(routes, len(depots))
    for vehicle, route in enumerate(routes):
        nodes = np.asarray(route, dtype=int).ravel()
        if not nodes.size:
            continue
        points = xy[np.r_[depots[vehicle], nodes, depots[vehicle]] - 1]
        color = COLORS[vehicle % len(COLORS)]
        ax.plot(points[:, 0], points[:, 1], color=color, lw=1.8, alpha=.9)
        for start, end in zip(points[:-1], points[1:]):
            delta = end-start
            if np.linalg.norm(delta) == 0:
                continue
            ax.annotate('', xy=start+.57*delta, xytext=start+.43*delta,
                        arrowprops=dict(arrowstyle='->', color=color,
                                        lw=1.5, mutation_scale=12))
    ax.scatter(xy[:demand, 0], xy[:demand, 1], s=53, c='white',
               edgecolor='#253847', linewidths=1.3, zorder=4)
    ax.scatter(xy[demand:2*demand, 0], xy[demand:2*demand, 1], marker='^',
               s=61, c='white', edgecolor='#253847', linewidths=1.3, zorder=4)
    depot_ids = np.unique(depots) - 1
    ax.scatter(xy[depot_ids, 0], xy[depot_ids, 1], marker='s',
               s=70, c='#253847', zorder=4)
    for request in range(demand):
        for node, label in [(request, f'P{request+1}'),
                            (request+demand, f'D{request+1}')]:
            ax.annotate(label, xy[node], xytext=(0, 9), ha='center',
                        textcoords='offset points', fontsize=12,
                        color='#182b3a', zorder=5,
                        bbox=dict(facecolor='white', edgecolor='none', pad=.15, alpha=.9))
    for index, node in enumerate(depot_ids):
        ax.annotate(f'Depot {index+1}', xy[node], xytext=(0, -19), ha='center',
                    textcoords='offset points', fontsize=10, color='#253847')
    transfer_ids = np.asarray(data.get('TS', []), dtype=int).ravel()
    used_transfers = np.intersect1d(np.concatenate(routes), transfer_ids)
    for node in used_transfers:
        ax.scatter(*xy[node-1], marker='D', s=55, c='#f0e3c6',
                   edgecolor='#253847', linewidth=1.2, zorder=4)
        label = f'T{int(np.where(transfer_ids == node)[0][0])+1}'
        ax.annotate(label, xy[node-1], xytext=(0, 9), ha='center',
                    textcoords='offset points', fontsize=12, color='#182b3a')
    ax.set_aspect('equal')
    # Include every customer and assigned depot when the example is adapted.
    visited = np.concatenate(routes) - 1
    visible = xy[np.r_[np.arange(2*demand), depot_ids, visited]]
    minimum = visible.min(axis=0)
    maximum = visible.max(axis=0)
    span = max(float(np.ptp(visible, axis=0).max()), 5)
    ax.set_xlim(minimum[0] - .10*span, maximum[0] + .10*span)
    ax.set_ylim(minimum[1] - .12*span, maximum[1] + .12*span)
    ax.set_xlabel('Synthetic x coordinate (km)', fontsize=10)
    ax.set_ylabel('Synthetic y coordinate (km)', fontsize=10)
    ax.tick_params(labelsize=9)
    ax.grid(color='#e6ebef', linewidth=.6)
    ax.set_axisbelow(True)
    handles = [Line2D([0], [0], color=COLORS[v % len(COLORS)], lw=2,
                      label=f'V{v+1} · {capacity} seats')
               for v, capacity in enumerate(capacities)]
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.5, .075),
               ncol=3, frameon=False, fontsize=9, handlelength=1.7, columnspacing=1.1)
    node_handles = [Line2D([], [], marker=marker, color='none',
                           markerfacecolor=face, markeredgecolor='#253847', markersize=6,
                           label=label)
                    for marker, face, label in [('o', 'white', 'Pickup (P)'),
                                                 ('^', 'white', 'Drop-off (D)'),
                                                 ('s', '#253847', 'Depot')]]
    if used_transfers.size:
        node_handles.append(Line2D([], [], marker='D', color='none', markerfacecolor='#f0e3c6',
                                   markeredgecolor='#253847', markersize=6, label='Transfer (T)'))
    fig.legend(handles=node_handles, loc='lower center', bbox_to_anchor=(.5, .025),
               ncol=len(node_handles), frameon=False, fontsize=9, handlelength=1, columnspacing=1.3)
    save_figure(fig, output)


def draw_schedule(data, schedule, output):
    """Plot exported departure-time loads without recomputing solver schedules."""
    demand = int(data['demand'])
    capacities = np.asarray(data['vhccapacity'], dtype=int).ravel()
    active = np.unique(schedule['vehicle'].astype(int))
    transfers = np.asarray(data.get('TS', []), dtype=int).ravel()
    if not len(active):
        fig = plt.figure(figsize=(3.6, 2.4))
        fig.text(.10, .86, 'Passenger loads',
                 fontsize=16, weight='bold', va='top', color='#182b3a')
        fig.text(.10, .55, 'No active vehicle routes', fontsize=14, color='#253847')
        fig.text(.10, .25, 'No service visits were recorded\nin the saved schedule.',
                 fontsize=12.5, color='#52616d')
        save_figure(fig, output)
        return
    compact = len(active) < 3
    height = 4.2 + .6*(len(active)-1) if compact else 1.35*len(active)+1.35
    fig, axes = plt.subplots(len(active), 1, figsize=(4.8, height),
                             sharex=True, squeeze=False)
    fig.subplots_adjust(left=.13, right=.97, top=.79, bottom=.28 if compact else .18, hspace=.65)
    fig.text(.13, .96, 'Passenger loads along each route',
             fontsize=15, weight='bold', va='top', color='#182b3a')
    fig.text(.13, .87 if compact else .90, 'Best visited plan · loads after service',
             fontsize=11, color='#52616d')
    earliest = float(schedule['departure'].min())
    latest = float(schedule['departure'].max())
    span = max(latest-earliest, 1)
    for ax, vehicle in zip(axes[:, 0], active):
        rows = schedule[schedule['vehicle'] == vehicle]
        color = COLORS[(vehicle-1) % len(COLORS)]
        capacity = capacities[vehicle-1]
        times = rows['departure']
        loads = rows['load_after_service']
        ax.step(times, loads, where='post', color=color, lw=1.8)
        ax.fill_between(times, loads, step='post', color=color, alpha=.10)
        ax.axhline(capacity, color='#7b8791', linestyle=(0, (4, 3)), lw=.8)
        ax.text(1, capacity+.08, f'{capacity} seats',
                transform=ax.get_yaxis_transform(), ha='right', va='bottom',
                fontsize=11, color='#52616d')
        for row in rows:
            node = int(row['node'])
            if node <= demand:
                marker, label = 'o', f'P{node}'
            elif node <= 2*demand:
                marker, label = '^', f'D{node-demand}'
            elif node in transfers:
                marker, label = 'D', f'T{int(np.where(transfers == node)[0][0])+1}'
            else:
                marker, label = 's', None
            ax.scatter(row['departure'], row['load_after_service'], marker=marker,
                       s=26, facecolor='white', edgecolor=color, linewidth=1, zorder=3)
            if label:
                ax.annotate(label, (row['departure'], row['load_after_service']),
                            xytext=(0, 7), textcoords='offset points',
                            ha='center', fontsize=11, color='#253847')
        ax.set_title(f'Vehicle {vehicle}', loc='left', fontsize=12, color=color, pad=4)
        ax.set_ylim(-.2, capacity+.55)
        ax.set_yticks(range(capacity+1) if capacity <= 6 else [0, capacity//2, capacity])
        ax.set_ylabel('Passengers', fontsize=11)
        ax.tick_params(labelsize=10)
        ax.set_xlim(earliest-span*.03, latest+span*.04)
        ax.grid(axis='x', color='#e6ebef', linewidth=.6)
        ax.set_axisbelow(True)
    axes[-1, 0].set_xlabel('Instance time (min)', fontsize=12)
    key = 'P = pickup · D = drop-off'
    if any(np.isin(schedule['node'], transfers)):
        key += ' · T = transfer'
    fig.text(.13, .09 if compact else .055, key, fontsize=11, color='#52616d')
    fig.text(.13, .035 if compact else .025, 'Squares = depot · Dashed line = capacity', fontsize=10, color='#52616d')
    save_figure(fig, output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=Path('results/demo'))
    parser.add_argument('--output', type=Path, default=Path('examples/demo_routes.svg'))
    parser.add_argument('--schedule-output', type=Path, default=Path('examples/demo_schedule.svg'))
    args = parser.parse_args()
    data = loadmat(args.input / 'instance.mat', simplify_cells=True)['data']
    run = loadmat(args.input / 'result.mat', simplify_cells=True)['result']
    initial_output = args.output.with_name(args.output.stem + '_initial' + args.output.suffix)
    draw_routes(data, data['inisolution1'], run['initialCost'], 'Initial route plan', initial_output)
    draw_routes(data, run['bestSolution'], run['bestCost'], 'Best visited route plan', args.output)
    schedule = np.atleast_1d(np.genfromtxt(args.input / 'schedule.csv', delimiter=',', names=True))
    draw_schedule(data, schedule, args.schedule_output)
    print(initial_output)
    print(args.output)
    print(args.schedule_output)


if __name__ == '__main__':
    main()
