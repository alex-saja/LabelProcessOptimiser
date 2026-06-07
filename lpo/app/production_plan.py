
import yaml
import box
import sys
import os
import streamlit as st
from io import BytesIO

sys.path.append(os.getcwd())

import lpo.lpo_be.optimiser as optimiser
import lpo.lpo_be.plotter as plotter
import lpo.lpo_be.classes as classes

def main():

    st.set_page_config(layout="wide")

    # Init states
    init_states()

    # Get input parameters from user
    order, st.session_state.cfg = collect_parameters()

    # Compute plan
    if st.session_state['compute']:
        compute_plan(order=order)

    # after plan has been computed, plot and offer other choice
    if st.session_state.num_computes:
        # check if feasible solution was found
        if st.session_state['plan'] is not None:

            # Plot optimal configuration
            col2 = plot_plan()

            # offer choices to end user
            interact_with_plan(col2=col2)
        else:
            st.text("Error! No optimal solution has been found satisfying parameters")

def init_states():

    # if already initialised, do not re-initialise
    if 'num_computes' in st.session_state:
        if st.session_state.num_computes:
            return

    # set global states to false
    for state in ['compute', 'save']:
        st.session_state[state] = False

    # save how many runs are performed
    st.session_state['num_computes'] = 0

    return


# Main app page
def collect_parameters():

    # Form for parameter entry
    st.title("Parameter Entry")

    # Create two columns
    col1, col2, col3 = st.columns(3)

    # Enter parameters inside columns
    with col1:
        n_labels = st.number_input("Number of labels", value=100, key="n_labels")

    with col2:
        label_length = st.number_input("Label length [millimeters]", value=30, key="label_length")

    with col3:
        label_width = st.number_input("Label width [millimeters]", value=70, key="label_width")

    # CSV file upload
    # st.header("CSV File Upload")
    # uploaded_file = st.file_uploader("Upload CSV file", type=["csv"])

    # requested order
    order = classes.Order(
        n_labels=n_labels,
        label_length=label_length,
        label_width=label_width,
    )

    # Load configuration file
    with open("config/printing_parameters.yml", "r") as stream:
        cfg = box.Box(yaml.safe_load(stream))

    expander = st.expander("Additional parameters (optional)")

    cfg = collect_extra_parameters(expander=expander, cfg=cfg)

    if st.button("Compute plan"):
        st.session_state['compute'] = True

    return order, cfg


def collect_extra_parameters(expander, cfg):

    expander.text("1. Coil parameters")
    col1, col2 = expander.columns(2)

    with col1:
        cfg.MAX_COIL_HEIGHT = st.number_input("Maximum coil height [millimeters]", value=cfg.MAX_COIL_HEIGHT, key="MAX_COIL_HEIGHT")
    with col2:
        cfg.MAX_COIL_EXTENSION = st.number_input("Maximum coil extension [millimeters]", value=cfg.MAX_COIL_EXTENSION, key="MAX_COIL_EXTENSION")

    expander.text("2. Minimum-maximum sheet dimensions")
    col1, col2, col3, col4 = expander.columns(4)
    with col1:
        cfg.MIN_SHEET_WIDTH = st.number_input("Minimum sheet width [millimeters]", value=cfg.MIN_SHEET_WIDTH, key="MIN_SHEET_WIDTH")
    with col2:
        cfg.MAX_SHEET_WIDTH = st.number_input("Maximum sheet width [millimeters]", value=cfg.MAX_SHEET_WIDTH, key="MAX_SHEET_WIDTH")
    with col3:
        cfg.MIN_SHEET_HEIGHT = st.number_input("Minimum sheet height [millimeters]", value=cfg.MIN_SHEET_HEIGHT, key="MIN_SHEET_HEIGHT")
    with col4:
        cfg.MAX_SHEET_HEIGHT = st.number_input("Maximum sheet height [millimeters]", value=cfg.MAX_SHEET_HEIGHT, key="MAX_SHEET_HEIGHT")

    expander.text("3. Margins")

    col1, col2, col3, col4 = expander.columns(4)
    with col1:
        HORIZONTAL_SHEET_MARGIN = st.number_input("Horizontal sheet margin [millimeters]", value=cfg.CSH_LEFT, key="HORIZONTAL_SHEET_MARGIN")
    with col2:
        VERTICAL_SHEET_MARGIN = st.number_input("Vertical sheet margin [millimeters]", value=cfg.CSV_TOP, key="VERTICAL_SHEET_MARGIN")
    with col3:
        HORIZONTAL_LABEL_MARGIN = st.number_input("Horizontal label margin [millimeters]", value=cfg.SLH_LEFT, key="HORIZONTAL_LABEL_MARGIN")
    with col4:
        VERTICAL_LABEL_MARGIN = st.number_input("Vertical label margin [millimeters]", value=cfg.SLV_TOP, key="VERTICAL_LABEL_MARGIN")

    cfg.CSH_LEFT = HORIZONTAL_SHEET_MARGIN
    cfg.CSH_RIGHT = HORIZONTAL_SHEET_MARGIN
    cfg.CSV_TOP = VERTICAL_SHEET_MARGIN
    cfg.CSV_MID = VERTICAL_SHEET_MARGIN
    cfg.CSV_BOTTOM = VERTICAL_SHEET_MARGIN
    cfg.SLH_LEFT = HORIZONTAL_LABEL_MARGIN
    cfg.SLH_MID = HORIZONTAL_LABEL_MARGIN
    cfg.SLH_RIGHT = HORIZONTAL_LABEL_MARGIN
    cfg.SLV_TOP = VERTICAL_LABEL_MARGIN
    cfg.SLV_MID = VERTICAL_LABEL_MARGIN
    cfg.SLV_BOTTOM = VERTICAL_LABEL_MARGIN

    return cfg


def compute_plan(order):

    # Run optimisation algorithm
    st.session_state['plan'], st.session_state['output_str'] = optimiser.find_best_plan(order=order, cfg=st.session_state.cfg)

    # update states
    st.session_state.compute = False

    # increase counter
    st.session_state.num_computes += 1

    return


def plot_plan():

    st.title("Production Plan")

    # Show output statistics
    st.write(st.session_state['output_str'])

    fig = plotter.plot_plan(cfg=st.session_state.cfg, plan=st.session_state.plan, plot_folder="plots/", streamlit=True)

    col1, col2 = st.columns([4, 1])

    with col1:
        st.pyplot(fig, use_container_width=False)

    with col2:
        buf = BytesIO()
        fig.savefig(buf, format="PDF")
        byte_im = buf.getvalue()

        st.download_button(
            label="Download PDF scheme",
            data=byte_im,
            file_name='Production plan scheme.pdf',
            mime="image/pdf",
        )

    return col2

def interact_with_plan(col2):

    with col2:
        if st.button("Save plan to history"):
            st.session_state['save'] = True

main()
