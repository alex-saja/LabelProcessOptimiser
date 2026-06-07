
from ortools.linear_solver import pywraplp
from ortools.sat.python import cp_model
import numpy as np

from lpo.lpo_be.classes import Plan, Order


def find_best_plan(order, cfg):

    # Iterate over two configuration types, divisor possibilities, and save the best result as optimal configuration
    best_obj = np.Inf
    best_orientation = None

    for orientation in ["horizontal", "vertical"]:
        for divisor in cfg.DIVISORS:
            model, solver, status, x, y, x_tot, delta_x, delta_y, num_labels_per_sheet_horizontal =\
                formulate_and_solve(orientation=orientation, divisor=divisor, order=order, cfg=cfg)
            print(
                f"Iteration with orientation '{orientation}' and divisor {divisor} - objective {solver.ObjectiveValue()} - status {status}")

            if status in [cp_model.FEASIBLE, cp_model.OPTIMAL]:
                if solver.ObjectiveValue() < best_obj:
                    print(f"Found best objective")
                    best_orientation = orientation
                    best_divisor = divisor
                    best_obj = solver.ObjectiveValue()

    plan = Plan()

    if best_obj < np.Inf:

        model, solver, status, x, y, x_tot, delta_x, delta_y, num_labels_per_sheet_horizontal =\
            formulate_and_solve(orientation=best_orientation, divisor=best_divisor, order=order,cfg=cfg)

        plan.num_sheets_per_strip = solver.Value(delta_y)
        plan.num_strips = solver.Value(delta_x)
        plan.num_rows = int(solver.Value(y) / plan.num_sheets_per_strip)
        plan.num_columns = num_labels_per_sheet_horizontal

        if best_orientation == "horizontal":
            plan.extent_x = order.label_length
            plan.extent_y = order.label_width
        elif best_orientation == "vertical":
            plan.extent_x = order.label_width
            plan.extent_y = order.label_length

        plan.strip_width = plan.num_columns * plan.extent_x + \
            (plan.num_columns - 1) * cfg.SLH_MID + cfg.CSH_LEFT + cfg.CSH_RIGHT + cfg.SLH_LEFT + cfg.SLH_RIGHT
        plan.sheet_width = plan.strip_width - cfg.CSH_LEFT - cfg.CSH_RIGHT
        plan.columns_in_last_strip = solver.Value(
            x) - (plan.num_strips - 1) * plan.num_columns
        plan.last_strip_width = plan.columns_in_last_strip * plan.extent_x + \
            (plan.columns_in_last_strip - 1) * \
            cfg.SLH_MID + cfg.CSH_LEFT + cfg.CSH_RIGHT + cfg.SLH_LEFT + cfg.SLH_RIGHT
        plan.sheet_height = plan.num_rows * \
            (plan.extent_y) + (plan.num_rows - 1) * cfg.SLV_MID + cfg.SLV_TOP + cfg.SLV_BOTTOM
        # total number of effective sheets
        plan.total_sheets = int(np.ceil(order.n_labels / (plan.num_rows * plan.num_columns)))

        print(
            f"Best orientation '{best_orientation}' and divisor '{best_divisor}'")
        print(f"x vale {solver.Value(x)} e y vale {solver.Value(y)}.\n ")
        output_str = \
            f"There are {plan.num_strips} strips, each composed of {plan.num_sheets_per_strip} sheets. \n "\
            f"Sheet size {plan.sheet_width} mm x {plan.sheet_height} mm. \n "\
            f"On each sheet, labels are arranged in "\
            f"{plan.num_rows} rows x {plan.num_columns} columns. \n"
        print(output_str)

        return plan, output_str
    else:
        output_str = "Unsolvable problem, no solution found - review constraints and problem definition"
        print(output_str)
        return None, output_str

def formulate_and_solve(orientation, divisor, order, cfg):
    # Compute upper bounds
    if orientation == "horizontal":
        U_x = int(np.floor((cfg.MAX_COIL_EXTENSION - cfg.CSH_LEFT -
                  cfg.CSH_RIGHT) / (order.label_length + cfg.SLH_MID)))
        U_y = int(np.floor((cfg.MAX_COIL_HEIGHT - cfg.CSV_TOP - cfg.CSV_BOTTOM) /
                  (order.label_width + cfg.SLV_MID)))
        M_y = int(np.ceil(np.log2(U_y + 1)))  # required for internal variables
        extent_x = order.label_length
        extent_y = order.label_width

    elif orientation == "vertical":
        U_x = int(np.floor((cfg.MAX_COIL_EXTENSION - cfg.CSH_LEFT -
                  cfg.CSH_RIGHT) / (order.label_width + cfg.SLH_MID)))
        U_y = int(np.floor((cfg.MAX_COIL_HEIGHT - cfg.CSV_TOP - cfg.CSV_BOTTOM) /
                  (order.label_length + cfg.SLV_MID)))
        M_y = int(np.ceil(np.log2(U_y + 1)))  # required for internal variables
        extent_x = order.label_width
        extent_y = order.label_length

    num_labels_per_sheet_horizontal = int(np.floor(
        (cfg.MAX_SHEET_WIDTH - cfg.SLH_LEFT + cfg.SLH_MID - cfg.SLH_RIGHT) / (extent_x + cfg.SLH_MID)))
    model = cp_model.CpModel()

    # decision variables
    x = model.NewIntVar(0, U_x, 'x')
    y = model.NewIntVar(0, U_y, 'y')
    x_tot = model.NewIntVar(0, cfg.MAX_COIL_EXTENSION, 'x_tot')
    y_list = {i: model.NewBoolVar(f'y_{i}') for i in range(M_y)}
    z_list = {i: model.NewIntVar(0, U_x, f'z_{i}') for i in range(M_y)}

    delta_x = model.NewIntVar(0, int(np.ceil(
        U_x / num_labels_per_sheet_horizontal)), 'delta_x')  # expresses number of strips

    # expresses number of sheets per strip
    delta_y = model.NewIntVar(0, max(cfg.SHEETS_PER_STRIP), 'delta_y')
    s_list = {j: model.NewIntVar(0, int(
        np.ceil(U_y / min(cfg.SHEETS_PER_STRIP))), f's_{j}') for j in cfg.SHEETS_PER_STRIP}
    delta_y_list = {j: model.NewBoolVar(f'delta_{j}')
                    for j in cfg.SHEETS_PER_STRIP}
    k_list = {j: model.NewIntVar(0, int(np.ceil(
        U_y / min(cfg.SHEETS_PER_STRIP) / divisor)), f'k_{j}') for j in cfg.SHEETS_PER_STRIP}

    # internal constraints
    if cfg.UNIFORM_STRIPS:
        # all strips have equal size (same width)
        model.Add(x == delta_x * num_labels_per_sheet_horizontal)
    else:
        # last strip is potentially smaller than all the others (reduced width)
        model.Add(x >= (delta_x - 1) * num_labels_per_sheet_horizontal)
        model.Add(x <= delta_x * num_labels_per_sheet_horizontal)

    model.Add(y == sum([y_list[i] * 2**i for i in range(M_y)]))
    model.Add(sum([z_list[i] * 2**i for i in range(M_y)]) >= order.n_labels)
    for i in range(M_y):
        model.Add(z_list[i] <= U_x * y_list[i])
        model.Add(z_list[i] <= x)
        model.Add(z_list[i] >= x - U_x * (1 - y_list[i]))

    # constraints on number of sheets per strip
    for j in cfg.SHEETS_PER_STRIP:
        model.Add(s_list[j] <= U_y * delta_y_list[j])
        model.Add(s_list[j] == divisor * k_list[j])
    model.Add(1 == sum([delta_y_list[j] for j in cfg.SHEETS_PER_STRIP]))
    model.Add(y == sum([j * s_list[j] for j in cfg.SHEETS_PER_STRIP]))
    model.Add(delta_y == sum([j * delta_y_list[j]
              for j in cfg.SHEETS_PER_STRIP]))

    # constraint on maximum extension
    model.Add(x_tot == delta_x * (cfg.SLH_LEFT + cfg.SLH_RIGHT) +
              x * (extent_x + cfg.SLH_MID) - delta_x * cfg.SLH_MID + delta_x * (cfg.CSH_LEFT + cfg.CSH_RIGHT))

    # limit on horizontal and vertical taking into account the margins
    model.Add(x_tot <= cfg.MAX_COIL_EXTENSION)
    model.Add((delta_y - 1) * cfg.CSV_MID + delta_y * (cfg.SLV_TOP + cfg.SLV_BOTTOM) + y *
              (extent_y + cfg.SLV_MID) - delta_y * cfg.SLV_MID + cfg.CSV_TOP + cfg.CSV_BOTTOM <= cfg.MAX_COIL_HEIGHT)

    # Limits on sheet size
    model.Add((extent_x + cfg.SLH_MID) * x <=
              (cfg.MAX_SHEET_WIDTH - cfg.SLH_LEFT - cfg.SLH_RIGHT + cfg.SLH_MID) * delta_x)
    model.Add((extent_x + cfg.SLH_MID) * x >=
              (cfg.MIN_SHEET_WIDTH - cfg.SLH_LEFT - cfg.SLH_RIGHT + cfg.SLH_MID) * delta_x)
    model.Add((extent_y + cfg.SLV_MID) * y <=
              (cfg.MAX_SHEET_HEIGHT - cfg.SLV_TOP - cfg.SLV_BOTTOM + cfg.SLV_MID) * delta_y)
    model.Add((extent_y + cfg.SLV_MID) * y >=
              (cfg.MIN_SHEET_HEIGHT - cfg.SLV_TOP - cfg.SLV_BOTTOM + cfg.SLV_MID) * delta_y)

    # objective function
    model.Minimize(x_tot)

    # solve
    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    return model, solver, status, x, y, x_tot, delta_x, delta_y, num_labels_per_sheet_horizontal
