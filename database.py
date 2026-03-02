import mysql.connector
from mysql.connector import Error
from datetime import datetime

# Change password only if you used something different
CONFIG = {
    'host': '127.0.0.1',
    'port': 3306,
    'database': 'soc_dashboard',
    'user': 'soc_user',
    'password': 'bluedash123'
}

class SOCDatabase:
    def __init__(self):
        self.conn = mysql.connector.connect(**CONFIG)
        self._create_tables_and_procedures()
        self._insert_sample_data_if_empty()

    def _create_tables_and_procedures(self):
        c = self.conn.cursor()

        # 1. Analysts – no dependencies
        c.execute("""CREATE TABLE IF NOT EXISTS analysts (
            analyst_id INT AUTO_INCREMENT PRIMARY KEY,
            name       VARCHAR(100) NOT NULL,
            email      VARCHAR(150) UNIQUE NOT NULL,
            role       VARCHAR(80) NOT NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

        # 2. Assets – no dependencies
        c.execute("""CREATE TABLE IF NOT EXISTS assets (
            asset_id   INT AUTO_INCREMENT PRIMARY KEY,
            hostname   VARCHAR(120) NOT NULL,
            ip_address VARCHAR(45) UNIQUE NOT NULL,
            os_type    VARCHAR(60) NOT NULL,
            location   VARCHAR(120),
            status     ENUM('Online','Offline','Maintenance') DEFAULT 'Online'
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

        # 3. Alerts – depends on assets
        c.execute("""CREATE TABLE IF NOT EXISTS alerts (
            alert_id     INT AUTO_INCREMENT PRIMARY KEY,
            asset_id     INT NOT NULL,
            timestamp    DATETIME DEFAULT CURRENT_TIMESTAMP,
            threat_type  VARCHAR(100) NOT NULL,
            severity     ENUM('Low','Medium','High','Critical') NOT NULL,
            description  TEXT NOT NULL,
            status       ENUM('New','Open','False Positive','Closed') DEFAULT 'New',
            INDEX idx_asset (asset_id),
            FOREIGN KEY (asset_id) REFERENCES assets(asset_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

        # 4. Incidents – depends on alerts AND analysts
        c.execute("""CREATE TABLE IF NOT EXISTS incidents (
            incident_id      INT AUTO_INCREMENT PRIMARY KEY,
            alert_id         INT UNIQUE NOT NULL,
            analyst_id       INT,
            opened_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
            status           ENUM('Open','Investigating','Resolved') DEFAULT 'Open',
            resolution_notes TEXT,
            INDEX idx_alert (alert_id),
            INDEX idx_analyst (analyst_id),
            FOREIGN KEY (alert_id)   REFERENCES alerts(alert_id)   ON DELETE CASCADE,
            FOREIGN KEY (analyst_id) REFERENCES analysts(analyst_id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""")

        # ... rest of the stored procedures creation code remains the same ...

        self.conn.commit()
        c.close()

    def _insert_sample_data_if_empty(self):
        c = self.conn.cursor()
        c.execute("SELECT COUNT(*) FROM assets")
        if c.fetchone()[0] == 0:
            # Sample data (so professor sees something immediately)
            c.executemany("INSERT INTO analysts (name,email,role) VALUES (%s,%s,%s)",
                          [('Alice Smith','alice@company.com','Senior Analyst'),
                           ('Bob Johnson','bob@company.com','Threat Hunter')])

            c.executemany("INSERT INTO assets (hostname,ip_address,os_type,location,status) VALUES (%s,%s,%s,%s,%s)",
                          [('WEB-SRV-01','192.168.10.10','Ubuntu 22.04','DC-A','Online'),
                           ('DB-SRV-02','192.168.10.20','Windows Server 2022','DC-B','Online'),
                           ('ENDP-045','192.168.20.45','Windows 11','Office-3','Offline')])

            c.executemany("INSERT INTO alerts (asset_id,threat_type,severity,description) VALUES (%s,%s,%s,%s)",
                          [(1,'Ransomware','Critical','Suspicious encryption activity on file share'),
                           (3,'Phishing','High','User clicked malicious link - credential theft')])

            c.execute("INSERT INTO incidents (alert_id,analyst_id,status) VALUES (1,1,'Open')")
            c.execute("INSERT INTO incidents (alert_id,analyst_id,status) VALUES (2,2,'Investigating')")

        self.conn.commit()
        c.close()

    # === READ methods (with search + sorting) ===
    def get_analysts(self, search="", sort_col="name", sort_dir="ASC"):
        c = self.conn.cursor(dictionary=True)
        query = "SELECT analyst_id, name, email, role FROM analysts WHERE %s='' OR name LIKE %s OR email LIKE %s OR role LIKE %s ORDER BY " + sort_col + " " + sort_dir
        like = f"%{search}%" if search else ""
        c.execute(query, (search, like, like, like))
        return c.fetchall()

    # Similar get_ methods for assets, alerts, incidents (full code below in the pasted version)

    def close(self):
        if self.conn.is_connected():
            self.conn.close()
