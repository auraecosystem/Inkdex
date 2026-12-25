# Quickstart (/docs/inkdex/getting-started/quickstart)



This page indexes a small Flask application and explores it. Every output below is what inkdex prints on it. It assumes inkdex is [installed](/docs/inkdex/getting-started/install) and your [license is activated](/docs/inkdex/getting-started/license) (`inkdex license status` shows it).

## The example application [#the-example-application]

Three files: routes, a database module, a file helper. Copy them into a folder to follow along, or use your own repository.

```python title="app/routes.py"
from flask import Flask, request, send_file
from flask_login import login_required

from app import db, files

app = Flask(__name__)


@app.route("/users")
def users():
    name = request.args["name"]
    return {"users": db.find_user(name)}


@app.get("/download")
def download():
    return send_file(files.upload_path(request.args["file"]))


@app.post("/admin/users")
@login_required
def create_user():
    db.add_user(request.form["name"], request.form["password"])
    return {"ok": True}
```

```python title="app/db.py"
import hashlib
import sqlite3

conn = sqlite3.connect("shop.db")


def find_user(name):
    sql = "SELECT id, name FROM users WHERE name = '" + name + "'"
    return conn.execute(sql).fetchall()


def add_user(name, password):
    digest = hashlib.md5(password.encode()).hexdigest()
    conn.execute("INSERT INTO users (name, password) VALUES (?, ?)", (name, digest))
```

```python title="app/files.py"
import os

UPLOADS = "/srv/shop/uploads"


def upload_path(name):
    return os.path.join(UPLOADS, name)
```

```text title="requirements.txt"
flask==2.2.0
flask-login==0.6.2
PyYAML==5.3
```

<Steps>
  <Step>
    ### Index it [#index-it]

  ```bash
    cd shop
    inkdex init
    inkdex index
  ```

  ```text
    initialized /home/me/shop/.inkdex
    added .inkdex/ to .gitignore
    6 files, 6 changed, 7 symbols, 0.3s (extract 0.1s, resolve 0.0s, security 0.2s)
  ```

    `init` creates the `.inkdex/` folder once. `index` reads the code; run it again after a change and it reads only what changed. In a terminal you see a spinner per phase.
  </Step>

  <Step>
    ### List the entry points [#list-the-entry-points]

  ```bash
    inkdex routes
  ```

  ```pas
    ┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
    │ kind         method   route          handler                  site               auth           │
    ╞═════════════════════════════════════════════════════════════════════════════════════════════════╡
    │ http.route   ANY      /users         app.routes.users         app/routes.py:10   -              │
    │ http.route   GET      /download      app.routes.download      app/routes.py:16   -              │
    │ http.route   POST     /admin/users   app.routes.create_user   app/routes.py:22   login_required │
    └─────────────────────────────────────────────────────────────────────────────────────────────────┘
  ```

    inkdex found the three Flask routes, their handler, and the authentication of the third one (`@login_required`). `inkdex routes --unauthenticated` keeps the two without any.
  </Step>

  <Step>
    ### Follow the data [#follow-the-data]

    Where does data from a request go? A **flow** goes from a **source** (here a request parameter) to a **sink** (a call with an effect, like a SQL query). `--unsanitized` keeps the flows with nothing on the way that protects the sink.

  ```bash
    inkdex sec flows --unsanitized
  ```

  ```pas
    ┌───────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
    │ source                                    sink                                category     depth   sanitizers │
    ╞═══════════════════════════════════════════════════════════════════════════════════════════════════════════════╡
    │ py.flask.request_param app/routes.py:11   py.sql.cursor_execute app/db.py:9   sql.query    1       -          │
    │ py.flask.request_param app/routes.py:17   py.path.build app/files.py:7        path.build   1       -          │
    │ py.flask.request_param app/routes.py:17   py.fs.open app/routes.py:17         fs.read      0       -          │
    │ py.flask.request_body app/routes.py:23    py.db.sql_write app/db.py:14        db.write     1       -          │
    └───────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
  ```

    `depth` is the number of calls between them. `--trace` shows each step:

  ```bash
    inkdex sec flows --to 'sql.*' --unsanitized --trace
  ```

  ```text
    py.flask.request_param app/routes.py:11 -> py.sql.cursor_execute app/db.py:9  [sql.query, depth 1, unsanitized]
      source  app/routes.py:11  users  py.flask.request_param
      call    app/routes.py:12  users  into find_user
      sink    app/db.py:9  find_user  py.sql.cursor_execute
  ```

    The `name` parameter of `GET /users` ends up in the SQL text of `find_user`. These are **facts**: whether they are vulnerabilities is what [inkdex-vuln](/docs/inkdex-vuln/quickstart) decides.
  </Step>

  <Step>
    ### Ask about the code [#ask-about-the-code]

  ```bash
    inkdex callers app.db.find_user         # who calls it
    inkdex search '*user*' --kind fn        # functions by name
    inkdex sec summary app.db.find_user     # what each parameter reaches, in words
    inkdex sec crypto                       # crypto primitives and their parameters
    inkdex deps list                        # dependencies, and how often the code imports them
  ```

  ```text
    param name → sql.query@L9 [py.sql.cursor_execute] (unsanitized, built)
    return ← db.read@L9 [py.db.fetch]
   ```

  ```pas
    ┌───────────────────────────────────────────────────────────────────┐
    │ manifest           name          declared   locked   scope   uses │
    ╞═══════════════════════════════════════════════════════════════════╡
    │ requirements.txt   PyYAML        ==5.3      5.3              0    │
    │ requirements.txt   flask         ==2.2.0    2.2.0            3    │
    │ requirements.txt   flask-login   ==0.6.2    0.6.2            1    │
    └───────────────────────────────────────────────────────────────────┘
  ```

    `PyYAML` is declared but never imported (`uses` 0). Every command takes `--json` for scripts.
  </Step>
</Steps>

## Next [#next]

* Scan it for vulnerabilities: [inkdex-vuln quickstart](/docs/inkdex-vuln/quickstart).
* What you can ask the index: [Exploring the index](/docs/inkdex/guides/exploring).
* What the words mean: [Security facts](/docs/inkdex/concepts/security-facts).
