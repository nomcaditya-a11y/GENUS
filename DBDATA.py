import psycopg2
import sys
import os
from datetime import datetime

# ==========================================
# 1. DATABASE CONFIGURATIONS
# ==========================================
DB_CONFIG = {
    "PKG1_MDM": {
       "host": "IP_ADDRESS",
        "port": "PORT",
        "dbname": "ConsumerManagement",
        "user": "USERNAME",
        "password": "PASSWORD",
    },
    "PKG1_HES": {
         "host": "IP_ADDRESS",
        "port": "PORT",
        "dbname": "ConsumerManagement",
        "user": "USERNAME",
        "password": "PASSWORD",
    },
    "PKG3_MDM": {
        "host": "IP_ADDRESS",
        "port": "PORT",
        "dbname": "ConsumerManagement",
        "user": "USERNAME",
        "password": "PASSWORD",
    },
    "PKG3_HES": {
        "host": "IP_ADDRESS",
        "port": "PORT",
        "dbname": "ConsumerManagement",
        "user": "USERNAME",
        "password": "PASSWORD",
    },
}


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def get_downloads_folder():
    if os.name == "nt":
        return os.path.join(os.environ["USERPROFILE"], "Downloads")
    return os.path.join(os.path.expanduser("~"), "Downloads")


def get_date_input(prompt):
    while True:
        date_str = input(f"{prompt} (YYYY-MM-DD): ").strip()

        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return date_str

        except ValueError:
            print("❌ Invalid date format. Use YYYY-MM-DD")


class SplitFileWriter:
    def __init__(self, base_path, max_lines=1000000):
        self.base_path = base_path.replace(".csv", "")
        self.max_lines = max_lines
        self.file_num = 1
        self.line_count = 0
        self.total_line_count = 0
        self.header = None

        self.file = open(
            f"{self.base_path}_Part{self.file_num}.csv",
            "wb"
        )

    def write(self, data):

        if not isinstance(data, bytes):
            data = bytes(data)

        if self.header is None:
            first_newline = data.find(b"\n")

            if first_newline != -1:
                self.header = data[: first_newline + 1]

        lines = data.splitlines(True)

        for line in lines:

            self.file.write(line)

            self.line_count += 1
            self.total_line_count += 1

            if self.total_line_count % 10000 == 0:
                print(
                    f"\r⏳ Progress: {self.total_line_count:,} records extracted...",
                    end="",
                    flush=True,
                )

            if self.line_count >= self.max_lines:

                self.file.close()

                self.file_num += 1

                self.file = open(
                    f"{self.base_path}_Part{self.file_num}.csv",
                    "wb"
                )

                if self.header:
                    self.file.write(self.header)
                    self.line_count = 1
                else:
                    self.line_count = 0

    def close(self):

        if self.file:
            self.file.close()

        if self.total_line_count > 0:
            print(
                f"\r✅ Progress: {self.total_line_count:,} records extracted!",
                flush=True,
            )


def execute_download(query, db_key, filename_prefix):

    creds = DB_CONFIG[db_key]

    download_path = os.path.join(
        get_downloads_folder(),
        f"{filename_prefix}.csv"
    )

    print(f"\n⏳ Connecting to {db_key} database ({creds['host']})...")

    try:
        conn = psycopg2.connect(**creds)

        cursor = conn.cursor()

        print(
            "✅ Connected! Downloading data... "
            "(Files auto-split at 10L rows)\n"
        )

        copy_sql = f"""
        COPY ({query})
        TO STDOUT
        WITH CSV HEADER
        """

        splitter = SplitFileWriter(
            download_path,
            max_lines=1000000
        )

        try:
            cursor.copy_expert(copy_sql, splitter)

        finally:
            splitter.close()

        print(f"\n🎉 SUCCESS! Data downloaded completely.")

        if splitter.file_num > 1:

            print(
                f"📁 Data split into "
                f"{splitter.file_num} parts."
            )

        else:

            print(
                f"📁 Location: "
                f"{download_path}_Part1.csv"
            )

    except psycopg2.OperationalError:

        print("\n❌ ERROR: Database connection failed.")
        print("Check VPN / DB accessibility.")

    except Exception as e:

        print(f"\n❌ ERROR:\n{e}")

    finally:

        if "conn" in locals() and conn:
            cursor.close()
            conn.close()


def main():

    clear_screen()

    print("========================================")
    print("      METERING DATA EXTRACTOR TOOL")
    print("========================================\n")

    # ==========================================
    # PACKAGE
    # ==========================================

    print("Select Package:")
    print("1: PKG-1")
    print("2: PKG-3")

    pkg_choice = input("Enter 1 or 2: ").strip()

    if pkg_choice == "1":

        pkg = "PKG1"

        input(
            "\n⚠️ Connect to PKG-1 VPN "
            "and press ENTER..."
        )

    elif pkg_choice == "2":

        pkg = "PKG3"

        input(
            "\n⚠️ Connect to PKG-3 VPN "
            "and press ENTER..."
        )

    else:
        print("Invalid choice.")
        sys.exit(1)

    # ==========================================
    # SYSTEM
    # ==========================================

    print("\nSelect System:")
    print("1: MDM")
    print("2: HES")

    sys_choice = input("Enter 1 or 2: ").strip()

    system = (
        "MDM"
        if sys_choice == "1"
        else "HES"
        if sys_choice == "2"
        else None
    )

    if not system:
        print("Invalid choice.")
        sys.exit(1)

    db_key = f"{pkg}_{system}"

    clear_screen()

    print(f"--- Environment Selected: {db_key} ---\n")

    query = ""
    filename = ""

    # ==========================================
    # MDM
    # ==========================================

    if system == "MDM":

        print("Select Data Type to Download:")
        print("1: Daily Energy")
        print("2: Load Profile")
        print("3: Consumer Mobile + KNO")

        if pkg == "PKG1":
            print("4: Bill Profile")

        data_choice = input("\nEnter choice: ").strip()

        if data_choice == "1":

            target_date = get_date_input(
                "\nEnter date for Daily Energy"
            )

            query = f"""
            SELECT id,
                   meter_id,
                   reading_date,
                   energy_kwh
            FROM eaa.daily_energies
            WHERE reading_date = '{target_date}'
            """

            filename = (
                f"MDM_DE_{pkg}_"
                f"{target_date.replace('-','')}"
            )

        elif data_choice == "2":

            target_date = get_date_input(
                "\nEnter date for Load Profile"
            )

            query = f"""
            SELECT meter_id,
                   block_end_date
            FROM profile.load_surveys
            WHERE block_end_date = '{target_date}'
            """

            filename = (
                f"MDM_LoadProfile_{pkg}_"
                f"{target_date.replace('-','')}"
            )

        elif data_choice == "3":

            query = """
            SELECT kno,
                   mobile
            FROM consumer
            """

            filename = f"MDM_Consumer_mobile_{pkg}"

        elif data_choice == "4" and pkg == "PKG1":

            target_date = get_date_input(
                "\nEnter date for Bill Profile"
            )

            query = f"""
            SELECT meter_id,
                   _168_hours
            FROM profile.load_surveys
            WHERE block_end_date = '{target_date}'
            """

            filename = (
                f"MDM_BillProfile_{pkg}_"
                f"{target_date.replace('-','')}"
            )

        else:
            print("Invalid choice.")
            sys.exit(1)

    # ==========================================
    # HES
    # ==========================================

    elif system == "HES":

        print("Select Data Type to Download:")
        print("1: Daily Energy (Specific Date)")
        print("2: Daily Energy (Latest / All)")
        print("3: Current Reverse")
        print("4: Bill History")
        print("5: Communication Status")

        data_choice = input("\nEnter choice: ").strip()

        # --------------------------------------
        # DAILY ENERGY
        # --------------------------------------

        if data_choice == "1":

            target_date = get_date_input(
                "\nEnter date for Daily Energy"
            )

            query = f"""
            SELECT meterid,
                   reading_date,
                   energy_kwh,
                   energy_kwh_export,
                   md_kw
            FROM mdp.daily_energy_profiles
            WHERE reading_date = '{target_date}'
            """

            filename = (
                f"HES_DE_{pkg}_"
                f"{target_date.replace('-','')}"
            )

        # --------------------------------------
        # DAILY ENERGY COUNT
        # --------------------------------------

        elif data_choice == "2":

            target_date = get_date_input(
                "\nEnter date"
            )

            query = """
            SELECT kno,
                   mobile
            FROM consumer
            """

            filename = (
                f"HES_DE_Count_{pkg}_"
                f"{target_date.replace('-','')}"
            )

        # --------------------------------------
        # CURRENT REVERSE
        # --------------------------------------

        elif data_choice == "3":

            from_date = get_date_input(
                "\nEnter From Date"
            )

            to_date = get_date_input(
                "\nEnter To Date"
            )

            query = f"""
            SELECT meterid,
                   event_date,
                   event_code
            FROM mdp.event_profiles
            WHERE event_code IN
            (
                '51','52','53',
                '54','55','56'
            )
            AND event_date >= '{from_date}'
            AND event_date <
            (
                '{to_date}'::date
                + interval '1 day'
            )
            """

            filename = (
                f"HES_CurrentReverse_{pkg}_"
                f"{from_date.replace('-','')}_"
                f"{to_date.replace('-','')}"
            )

        # --------------------------------------
        # BILL HISTORY
        # --------------------------------------

        elif data_choice == "4":

            start_date = get_date_input(
                "\nEnter START date"
            )

            query = f"""
            SELECT *
            FROM meter_data.history_bill_profiles
            WHERE reading_date = '{start_date}'
            """

            filename = (
                f"HES_BillHistory_{pkg}_"
                f"{start_date.replace('-','')}"
            )

        # --------------------------------------
        # COMMUNICATION STATUS
        # --------------------------------------

        elif data_choice == "5":

           

            query = f"""
            SELECT meterid,lastcommunicationdatetime, firstcommunicationdatetime
            FROM public.view_firstmetercommunication
            """

            filename = (
                f"HES_Communication_{pkg}_"
                
            )

        else:
            print("Invalid choice.")
            sys.exit(1)

    # ==========================================
    # EXECUTE DOWNLOAD
    # ==========================================

    execute_download(
        query,
        db_key,
        filename
    )


if __name__ == "__main__":
    main()