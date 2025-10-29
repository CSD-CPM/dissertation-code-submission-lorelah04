import os
import sys
import shutil
import datetime as dt
import json
import subprocess
import tempfile
import calendar

from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for, send_from_directory
import pandas as pd
import plotly.express as px
import plotly.io as pio
import plotly.graph_objects as go
from scipy import stats

views = Blueprint('views', __name__)

@views.route('/')
def home():
    return render_template('home.html')


@views.route('/upload_data')
def upload_data():
    return render_template('upload-data.html')


@views.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file uploaded'}), 400

    file = request.files['file']
    if not file.filename.endswith('.csv'):
        return jsonify({'success': False, 'error': 'Only CSV files allowed'}), 400

    try:
        # Ensure upload folders exist
        os.makedirs('./uploads/previous-uploads', exist_ok=True)
        os.makedirs('./uploads/validations', exist_ok=True)

        # Move old uploaded-file CSVs to previous-uploads
        for old_file in os.listdir("./uploads"):
            if old_file.startswith("uploaded-file") and old_file.endswith(".csv"):
                source_path = os.path.join("./uploads", old_file)
                destination_path = os.path.join("./uploads/previous-uploads", old_file)

                if os.path.exists(destination_path):
                    os.remove(destination_path)

                shutil.move(source_path, destination_path)

        # Save new upload with timestamp
        timestamp = dt.datetime.now().strftime('%d-%m-%Y_%H-%M')
        filename = f'uploaded-file_{timestamp}.csv'
        save_path = os.path.join('./uploads', filename)
        file.save(save_path)

        # Remove old validation result if exists
        result_path = "./uploads/validations/validation_result.json"
        if os.path.exists(result_path):
            os.remove(result_path)

        # Run notebook (execute only, don’t export)
        subprocess.run(
            [
                sys.executable, "-m", "jupyter", "nbconvert",
                "--to", "notebook",
                "--execute", "./notebooks/clean_data.ipynb",
                "--output", "clean_data_out.ipynb",
                "--output-dir", "./notebooks/output"
            ],
            check=False
        )

        # Read validation result
        if not os.path.exists(result_path):
            return jsonify({'success': False, 'error': 'Validation result missing'}), 500

        with open(result_path) as f:
            result = json.load(f)

        if result.get("success"):
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@views.route('/process_data')
def process_data():
    upload_dir = './uploads/'
    uploads = os.listdir(upload_dir)
    csv_uploads = []

    for i in uploads:
        if i.endswith('.csv'):
            csv_uploads.append(i)

    if len(csv_uploads) > 1:
        return redirect(url_for('views.manage_multiple_uploads', csv_uploads=','.join(csv_uploads)))

    try:
        csv_path = os.path.join(upload_dir, csv_uploads[0])
        df = pd.read_csv(csv_path)

    except Exception as e:
        df = None
        print(e)

    return render_template('process-data.html', df=df)


@views.route('/train', methods=['POST'])
def train():
    try:
        # Ensure validations folder exists
        os.makedirs('./uploads/validations', exist_ok=True)

        # Remove old validation result if exists
        result_path = "./uploads/validations/validation_model_result.json"
        if os.path.exists(result_path):
            os.remove(result_path)

        # Run notebook (execute only, don't export)
        subprocess.run(
            [
                sys.executable, "-m", "jupyter", "nbconvert",
                "--to", "notebook",
                "--execute", "./notebooks/model_training.ipynb",
                "--output", "model_training_out.ipynb",
                "--output-dir", "./notebooks/output"
            ],
            check=False
        )

        # Check if notebook wrote validation JSON
        if not os.path.exists(result_path):
            return jsonify({'success': False, 'error': 'Validation result missing'}), 500

        with open(result_path, 'r') as f:
            result = json.load(f)

        # Return proper status depending on cell validation
        if result.get("success"):
            return jsonify(result), 200
        else:
            return jsonify(result), 400

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500



@views.route('/visualizations')
def visualizations():
    uploads = os.listdir('./uploads/')
    csv_uploads = []

    # Visuals variables
    most_sold_div = None
    least_sold_div = None
    least_sold_category_div = None
    month_div = None
    best_products_div = None

    for i in uploads:
        if i.endswith('.csv'):
            csv_uploads.append(i)

    if len(csv_uploads) > 1:
        return redirect(url_for('views.manage_multiple_uploads', csv_uploads=','.join(csv_uploads)))

    try:
        df = pd.read_csv(f'./uploads/{csv_uploads[0]}')

        if df is not None:
            try:
                # Save to temp file
                df.to_pickle(tempfile.gettempdir() + "/df_cache.pkl")

                pio.templates.default = "plotly_white"

                # Create Boxcox Columns
                cols = ["Amount", "weight_no", "tot_weight", "Price", "Cost"]
                for col in cols:
                    df[col] = df[col].astype(float)  # convert to float
                    df[col] = df[col] + 1e-5  # add tiny constant to avoid 0 or negatives

                    # Apply Box-Cox
                    df[f"{col}_boxcox"], lambda_ = stats.boxcox(df[col])

                cols_boxcox = ["Amount_boxcox", "weight_no_boxcox", "tot_weight_boxcox", "Price_boxcox", "Cost_boxcox"]

                # Create IQR Columns
                for col in cols_boxcox:
                    # Compute Q1, Q3, and IQR
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1

                    # Define lower and upper bounds
                    lower_bound = Q1 - 1.5 * IQR
                    upper_bound = Q3 + 1.5 * IQR

                    # Optional: filter outliers (just for info)
                    df_iqr_filtered = df[(df[col] >= lower_bound) & (df[col] <= upper_bound)]

                    # Clip values to cap outliers
                    df[f"{col.replace('_boxcox', '')}_iqr"] = df[col].clip(lower=lower_bound, upper=upper_bound)

                # Find the most sold products
                most_sold = (
                    df.groupby(["ID_product", "Description"])["Amount_iqr"]
                    .sum()
                    .reset_index()
                    .sort_values(by="Amount_iqr", ascending=False)
                )

                # --- Plot chart of top 10 products ---
                top_10 = most_sold.head(10)

                fig = px.bar(
                    top_10,
                    x="Description",
                    y="Amount_iqr",
                    text="Amount_iqr",
                    title="Top 10 Most Sold Products",
                    labels={"Description": "Product", "Amount_iqr": "Total Amount Sold"},
                    color="Amount_iqr",
                    color_continuous_scale="Blues"
                )

                fig.update_traces(texttemplate="%{text:.2s}", textposition="outside")

                fig.update_layout(
                    height=700,
                    margin=dict(t=100),
                    xaxis_tickangle=-45,
                    yaxis_title="Total Amount Sold",
                    xaxis_title="Product",
                    uniformtext_minsize=8,
                    uniformtext_mode="hide",
                    plot_bgcolor="white"
                )

                most_sold_div = pio.to_html(fig, full_html=False)

                # --- 20 least sold products ---
                least_sold_products = (
                    df.groupby(["ID_product", "Description"])["Amount_iqr"]
                    .sum()
                    .reset_index()
                    .sort_values(by="Amount_iqr", ascending=True)
                    .head(20)
                )

                # --- Plot an interactive horizontal bar chart ---
                fig_least = px.bar(
                    least_sold_products,
                    x="Amount_iqr",
                    y="Description",
                    orientation="h",
                    text="Amount_iqr",
                    title="20 Least Sold Products",
                    labels={"Amount_iqr": "Total Amount Sold", "Description": "Product"},
                    color="Amount_iqr",
                    color_continuous_scale="Blues"
                )

                fig_least.update_traces(texttemplate="%{text:.2s}", textposition="outside")

                fig_least.update_layout(
                    height=700,
                    yaxis=dict(autorange="reversed"),  # smallest appears on top
                    plot_bgcolor="white",
                    xaxis_title="Total Amount Sold",
                    yaxis_title="Product",
                    uniformtext_minsize=8,
                    uniformtext_mode="hide"
                )

                least_sold_div = pio.to_html(fig_least, full_html=False)

                # --- Least sold category for each month ---
                least_sold_category_div = (
                    df.groupby(["Month", "Category"])["Amount_iqr"]
                    .sum()
                    .reset_index()
                    .sort_values(by=["Month", "Amount_iqr"], ascending=[True, True])
                    .groupby("Month")
                    .first()
                    .reset_index()
                )

                # Sort by Month
                least_sold_category_div = least_sold_category_div.sort_values("Month")

                fig_least_category = px.bar(
                    least_sold_category_div,
                    x=least_sold_category_div["Month"].astype(str),
                    y="Amount_iqr",
                    color="Amount_iqr",
                    color_continuous_scale="Blues",
                    text="Category",
                    title="Least Sold Category per Month",
                    labels={"Month": "Month", "Amount_iqr": "Total Amount Sold"}
                )

                fig_least_category.update_traces(
                    textposition="outside",
                    textfont=dict(size=11, color="black")
                )

                fig_least_category.update_layout(
                    # height=600,
                    margin=dict(t=100, b=40, l=40, r=40),
                    plot_bgcolor="white",
                    xaxis_title="Month",
                    yaxis_title="Total Amount Sold",
                    uniformtext_minsize=8,
                    uniformtext_mode="hide",
                    title=dict(y=0.95, x=0.5, xanchor="center", yanchor="top")
                )

                least_sold_category_div = pio.to_html(fig_least_category, full_html=False)

                # Best Product per Month
                monthly_product_sales = (
                    df.groupby(["Month", "Description"])["Amount_iqr"]
                    .sum()
                    .reset_index()
                )

                best_per_month = (
                    monthly_product_sales.loc[
                        monthly_product_sales.groupby("Month")["Amount_iqr"].idxmax()
                    ]
                    .sort_values("Month")
                )

                best_per_month["Month"] = best_per_month["Month"].apply(lambda x: calendar.month_abbr[int(x)])

                fig_best_products = go.Figure()

                fig_best_products.add_trace(go.Bar(
                    x=best_per_month["Month"],
                    y=best_per_month["Amount_iqr"],
                    marker_color="skyblue",
                    name="Best-Selling Product"
                ))

                fig_best_products.update_layout(
                    title="Best-Selling Product per Month (March–July)",
                    title_x=0.5,
                    title_font=dict(size=18),
                    xaxis_title="Month",
                    yaxis_title="Units Sold",
                    margin=dict(l=40, r=40, t=60, b=40),
                    plot_bgcolor="white",
                    bargap=0.3,
                    showlegend=False
                )

                best_products_div = pio.to_html(fig_best_products, full_html=False)

                # Bar chart for Month
                monthly_sales = (
                    df.groupby("Month")["Amount_iqr"]
                    .sum()
                    .reset_index()
                    .sort_values("Month")
                )

                best_month = monthly_sales.loc[monthly_sales["Amount_iqr"].idxmax()]

                monthly_sales["Month"] = monthly_sales["Month"].apply(lambda x: calendar.month_abbr[int(x)])

                bar_colors = [
                    "blue" if m == calendar.month_abbr[int(best_month["Month"])] else "lightblue"
                    for m in monthly_sales["Month"]
                ]

                fig_month = go.Figure()

                fig_month.add_trace(go.Bar(
                    x=monthly_sales["Month"],
                    y=monthly_sales["Amount_iqr"],
                    marker_color=bar_colors,
                    name="Monthly Sales"
                ))

                fig_month.update_layout(
                    title="Total Sales per Month",
                    title_x=0.5,
                    title_font=dict(size=18),
                    xaxis_title="Month",
                    yaxis_title="Units Sold",
                    margin=dict(l=40, r=40, t=60, b=40),
                    plot_bgcolor="white",
                    bargap=0.3,
                    showlegend=False
                )

                month_div = pio.to_html(fig_month, full_html=False)

            except Exception as e:
                flash(f'Unable to load chart. Error: {e}')

    except Exception as e:
        df = None
        print(e)

    return render_template('visualizations.html', df=df, most_sold_div=most_sold_div, least_sold_div=least_sold_div,
                           least_sold_category_div=least_sold_category_div, month_div=month_div, best_products_div=best_products_div)


@views.route('/download_excluded')
def download_excluded():
    file_path = os.path.join(os.getcwd(), 'notebooks', 'output')
    filename = 'predictions_results.csv'
    return send_from_directory(directory=file_path, path=filename, as_attachment=True, download_name='Predicted churners.csv')


@views.route('/manage-multiple-uploads', methods=['GET', 'POST'])
def manage_multiple_uploads():
    if request.method == 'GET':
        # Get CSV files from query parameter or scan directory
        csv_files_param = request.args.get('csv_uploads', '')
        if csv_files_param:
            csv_uploads = csv_files_param.split(',')
        else:
            uploads = os.listdir('./uploads/')
            csv_uploads = [f for f in uploads if f.endswith('.csv')]

        return render_template('manage-multiple-uploads.html', csv_files=csv_uploads)

    elif request.method == 'POST':
        # Handle file selection from the form
        selected_file = request.form.get('selected_file')
        if selected_file:
            try:
                # Get all CSV files in uploads directory
                uploads = os.listdir('./uploads/')
                csv_uploads = [f for f in uploads if f.endswith('.csv')]

                # Move all non-selected CSV files to previous-uploads
                os.makedirs('./uploads/previous-uploads', exist_ok=True)
                for csv_file in csv_uploads:
                    if csv_file != selected_file:
                        shutil.move(f'./uploads/{csv_file}', f'./uploads/previous-uploads/{csv_file}')

                # Redirect back to visualizations (it will load the remaining file)
                flash('Files not selected moved inside previous-uploads', category='success')
                return redirect(url_for('views.visualizations'))

            except Exception as e:
                print(e)
                flash('Failed to process file selection', category='error')
                return render_template('manage-multiple-uploads.html',
                                       csv_files=os.listdir('./uploads/'))

        flash('No file selected', category='error')
        return render_template('manage-multiple-uploads.html',
                               csv_files=os.listdir('./uploads/'))
    return None
