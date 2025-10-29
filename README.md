# Setup (Development)

1. Clone the repository:
   
   ```bash
    git clone https://github.com/CSD-CPM/dissertation-code-submission-lorelah04.git
    ```

2. Create a virtual environment:
   ```bash
    python -m venv .venv
    .venv\Scripts\activate     # Windows
    source .venv/bin/activate  # Linux/macOS
    pip install -r requirements.txt
    ```
   
3. Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
   
4. Create a `.env` file in the project root and add the following fields:
    ```env
    SECRET_KEY = 'yourSecretKey'
    ```

5. Run the app:
    ```bash
    flask run
    ```
   
6. Open you browser at:
    ```bash
    http://127.0.0.1:5000/
    ```

# notebooks folder
Holds the notebooks used to train the model

## output subfolder
Holds the runs of the notebooks (last copy)

# uploads folder
Stores the latest file uploaded by the user, validations and previous uploads

## previous-uploads
Stores the previous files uploaded by the user

## validations
Stores json data for the status of the last data validation

# .env
Stores environment variables to be accessed securely

# Website folder

## __init__
* Makes the folder a python package
* Has the code to create a Flask App
* Registers views to the app

## static folder
Holds static assets such as CSS/JS and images and sample csvs
* css folder
* js folder
* samples folder

## templates folder
Holds the Jinja HTML templates used for the app

### Handle templates
* All templates extend from the base.html template
* You can add/manage pages using Jinja blocks
To add a new template being with {% extends 'base.html' %}, 
change base.html with any other template  if needed
* Update code blocks in this format:
   ```Jinja
    {% block block_name %}
        block_content
    {% endblock %}
    ```
    Change `block_name` for the actual blocks name and place 
    HTML/Jinja content inside the `block_content`


* The base templates include jinja blocks for:
  * Page titile
  * Extra styles
  * Extra head scripts
  * Navbar logo/link
  * Navbar links
  * Page content
  * Extra scripts (right before the end of the `body` tag)

## views.py
Handles routing for the app

### Normal views
Render Jinja templates and return them as HTML (home, upload_file...)

### Upload endpoint
Get called through upload-data.js and handles functionality 
to save the file in the uploads folder\

### Colab notebooks
Here are placed the notebooks of the work done from preprocessing to model creation, everything is explained step by step in the dissertation 