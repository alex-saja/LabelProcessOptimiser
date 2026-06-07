import os.path
from datetime import datetime

import matplotlib.pyplot as plt
import matplotlib.patches as patches


def plot_plan(cfg,
              plan,
              plot_folder,
              streamlit=False,
              ):
    # Plot optimal configuration
    # Create figure and axes

    fig, ax = plt.subplots(figsize=(30,8))

    # Add strips
    for s in range(plan.num_strips):
      if s == 0:
        rect = patches.Rectangle((0, 0), plan.strip_width, cfg.MAX_COIL_HEIGHT,
                                linewidth=1, edgecolor='r', facecolor='none', label='Strips')
      elif s == plan.num_strips - 1:
        rect = patches.Rectangle((s * plan.strip_width, 0), plan.last_strip_width, cfg.MAX_COIL_HEIGHT,
                                linewidth=1, edgecolor='r', facecolor='none')
      else:
        rect = patches.Rectangle((s * plan.strip_width, 0), plan.strip_width, cfg.MAX_COIL_HEIGHT,
                                linewidth=1, edgecolor='r', facecolor='none')
      ax.add_patch(rect)

    # Add sheets
    num_sheets_drawn = 0
    for s in range(plan.num_strips):
      for f in range(plan.num_sheets_per_strip):
        if num_sheets_drawn == 0:
          rect = patches.Rectangle((s * plan.strip_width + cfg.CSH_LEFT, cfg.CSV_TOP + f * (cfg.CSV_MID + plan.sheet_height)), plan.sheet_width, plan.sheet_height,
                                  linewidth=1, edgecolor='b', facecolor='none', label='Sheets')
        else:
          rect = patches.Rectangle((s * plan.strip_width + cfg.CSH_LEFT, cfg.CSV_TOP + f * (cfg.CSV_MID + plan.sheet_height)), plan.sheet_width, plan.sheet_height,
                              linewidth=1, edgecolor='b', facecolor='none')
        ax.add_patch(rect)
        num_sheets_drawn += 1

        if num_sheets_drawn == plan.total_sheets:
          break
      else:
        # Continue if the inner loop wasn't broken.
        continue
        # Inner loop was broken, break the outer.
      break
            
    # Add labels
    for e_x in range(plan.num_columns):
      for e_y in range(plan.num_rows):
        if (e_x == 0) & (e_y == 0):
          rect = patches.Rectangle((cfg.CSH_LEFT + cfg.SLH_LEFT + (e_x * (plan.extent_x + cfg.SLH_MID)), cfg.CSV_TOP + cfg.SLV_TOP + (e_y * (plan.extent_y + cfg.SLV_MID))),
                                   plan.extent_x, plan.extent_y,
                                  linewidth=0.5, edgecolor='k', label='Labels')
        else:
          rect = patches.Rectangle((cfg.CSH_LEFT + cfg.SLH_LEFT + (e_x * (plan.extent_x + cfg.SLH_MID)), cfg.CSV_TOP + cfg.SLV_TOP + (e_y * (plan.extent_y + cfg.SLV_MID))),
                                   plan.extent_x, plan.extent_y,
                                  linewidth=0.5, edgecolor='k')
        ax.add_patch(rect)


    ax.set_xlim([-100, plan.num_strips * plan.strip_width + 300])
    ax.set_ylim([-100, cfg.MAX_COIL_HEIGHT + 100])

    ax.set_aspect('equal', adjustable='box')
    
    plt.axis('scaled')
    plt.legend()

    if streamlit is False:
        plt.savefig(os.path.join(plot_folder, f'plot_{datetime.now()}.pdf'))
        return None
    else:
        return fig
