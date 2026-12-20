# Flask-and-MongoDB

Stackroom is a small DevOps workshop registration app. Flask reads three workshops from `data/workshops.json`. The form uses the same file, so a change to the list appears in both places on the next request. PyMongo saves each registration in MongoDB.

## Quick start in the extracted assignment folder

Open a terminal in the folder containing `app.py` and run the following command on Linux.

```bash
bash run.sh
```

The launcher creates a Python virtual environment and installs the packages on the first run. The assignment ZIP includes an `atlas.local` URI template with the cluster address and database username. Check the displayed hostname, then enter the **database password** at the hidden prompt. Use the original password, including any special characters. The app encodes it in memory. Press Enter with an empty password to preview the page and API without saving.

Visit [the registration form](http://127.0.0.1:5000/). Use **Ctrl+C** to stop the server. For a separate database check, `bash run.sh --verify` submits one new test registration and reads it back. Run `bash run.sh --test` for the offline unit tests. The public repository omits the personal template. Use the manual setup below for a different account.

## Manual setup for a new clone

Use Python 3.12 and a terminal in the project folder. These commands work in Bash on Linux.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp .env.example .env
```

Copy the template only once. If you already have a private `.env`, edit that file instead.

### Connect MongoDB Atlas

1. Open [MongoDB Atlas](https://cloud.mongodb.com/). Choose a project and an existing cluster, or [create a free cluster](https://www.mongodb.com/docs/atlas/tutorial/deploy-free-tier-cluster/).
2. Create a database user with read and write access to the `devops_lab` database. Use this database user's credentials for the app. Allow the computer's current public IP in the project IP access list.
3. Choose **Connect → Drivers → Python** for the cluster. Copy the driver URI starting with `mongodb+srv://`. Fill in the database username and password. Percent-encode special characters in the username or password, and keep the connection options supplied by Atlas.
4. In `.env`, set `MONGODB_URI` to the completed URI. Leave `MONGODB_DATABASE=devops_lab` and `MONGODB_COLLECTION=registrations`. Keep `.env` private and outside any submitted archive. For local development, leaving `SECRET_KEY` blank generates a new session key on each start.
5. Start Flask, or restart it after changing `.env`.

```bash
python3 app.py
```

Open [the form](http://127.0.0.1:5000/) and choose a workshop. Enter a name and a valid email address and click **Register for workshop**. Check **Data Explorer → devops_lab → registrations** in Atlas. Look for the email you just submitted. Each document contains a name, an email in lowercase, a workshop ID, a UTC submission time and a MongoDB document ID.

For the local test option, run a local MongoDB server and use `MONGODB_URI=mongodb://127.0.0.1:27017/` for the default port. The app uses the same insertion code for either connection. Without a URI, the workshop list and form still load and saving reports a configuration error.

## Check the two tasks

| Request | Result |
| --- | --- |
| `GET /api` | HTTP 200 with the JSON array read from disk. A missing or invalid file returns a JSON error with HTTP 500. |
| `GET /` | The registration form with the current workshop choices. |
| `POST /` | Valid input triggers one `insert_one()`. An acknowledged write redirects with HTTP 303 to `/success`. |
| `GET /success` | Shows “Data submitted successfully” once after a successful registration. A direct visit without a registration returns to the form. |
| Invalid input or a database error | HTTP 400 or 503 on the same form with the entered values preserved. No redirect. |

With Flask running, open a second terminal to view the API.

```bash
curl -s http://127.0.0.1:5000/api | python3 -m json.tool
```

For the following checks activate the virtual environment in the project folder. The test client runs Flask in the same process, so a separate web server is optional.

```bash
source .venv/bin/activate
python3 -m unittest -q
python3 verify_insert.py --submit-sample
```

The 13 unit tests use a mock collection and require no credentials. The last command **writes one sample registration** to the configured database, follows the success redirect and queries the collection by a unique test email. It leaves the record in place so you can match the printed ID and email in Data Explorer. Run it only against a database intended for this exercise.

To check validation, enter `riya.example.com` as the email. Correct it to `riya@example.com` and submit again. If a valid submission gives a database error, check the URI, database user permissions, cluster availability and current IP access, then restart Flask. The page hides private driver details.

## Test environment

The direct PyMongo tests ran against local MongoDB 7.0.24. A separate browser submission used the Flask app with a collection adapter connected to MongoDB Atlas. Atlas stored the test record and returned the same ID when queried by email. The submission ZIP includes the Word report, screenshots and `atlas_check.json` with that result. The password-based PyMongo login to Atlas can be checked from the authorized computer with `bash run.sh --verify`.

[PyMongo connection guide](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/connect/connection-targets/) · [GitHub repository](https://github.com/shubhamberiwal2006-png/Flask-and-MongoDB)
