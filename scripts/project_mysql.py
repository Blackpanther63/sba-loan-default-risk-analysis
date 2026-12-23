"""Start the private Windows MySQL 8 instance for this project."""
import os
import secrets
import subprocess
import time
from pathlib import Path

import pymysql


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SERVER = Path(os.getenv("MYSQLD_PATH", "C:/Program Files/MySQL/MySQL Server 8.0/bin/mysqld.exe"))
IMPORT = DATA / "mysql_import"
STORE = DATA / "mysql"
KEY = DATA / "mysql.key"
PORT = 33317


def connect():
    return pymysql.connect(host="127.0.0.1", port=PORT, user="root",
                           password=KEY.read_text(encoding="ascii"), charset="utf8mb4")


def start():
    IMPORT.mkdir(exist_ok=True)
    options = [str(SERVER), "--no-defaults", f"--datadir={STORE.as_posix()}"]
    if not STORE.exists():
        subprocess.run(options + ["--initialize", "--secure-file-priv=NULL",
                                  f"--log-error={(DATA / 'mysql-init.log').as_posix()}"], check=True)
    if not KEY.exists():
        KEY.write_text(secrets.token_hex(32), encoding="ascii")
    bootstrap = DATA / "mysql-bootstrap.sql"
    if not (DATA / "mysql.ready").exists():
        bootstrap.write_text("ALTER USER 'root'@'localhost' IDENTIFIED BY '" +
                             KEY.read_text(encoding="ascii") + "';\n", encoding="ascii")
        options.append(f"--init-file={bootstrap.as_posix()}")
    process = subprocess.Popen(options + [
        "--bind-address=127.0.0.1", f"--port={PORT}", "--mysqlx=OFF", "--skip-log-bin",
        f"--secure-file-priv={IMPORT.as_posix()}", f"--log-error={(DATA / 'mysql.log').as_posix()}",
    ], creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(90):
            if process.poll() is not None:
                raise RuntimeError("MySQL stopped. Check data/mysql.log")
            try:
                db = connect()
            except pymysql.OperationalError:
                time.sleep(1)
                continue
            with db.cursor() as cursor:
                cursor.execute("SELECT @@datadir, VERSION()")
                directory, version = cursor.fetchone()
                if Path(directory).resolve() != STORE or not version.startswith("8."):
                    db.close()
                    raise RuntimeError("Expected the project MySQL 8 data directory")
            (DATA / "mysql.ready").touch()
            return process, db
        raise TimeoutError("Check the project MySQL server log")
    finally:
        bootstrap.unlink(missing_ok=True)


if __name__ == "__main__":
    server, connection = start()
    print("Project MySQL is running. Press Enter to stop.")
    try:
        input()
    finally:
        with connection.cursor() as cursor:
            cursor.execute("SHUTDOWN")
        connection.close()
        server.wait(timeout=60)
