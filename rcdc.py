import psycopg2
import sys
import re
from datetime import datetime

# ==========================================
# 🛑 SERVER 1: CURRENT STATUS (Option 1)
# ==========================================
DB1_HOST = "192.168.100.32"
DB1_PORT = "6657"
DB1_NAME = "mdms_db"
DB1_USER = "piyushs"
DB1_PASS = "Gen@$@321"

# ==========================================
# 🛑 SERVER 2: ALL-TIME STATUS (Option 2)
# ==========================================
DB2_HOST = "192.168.100.29"
DB2_PORT = "6657"
DB2_NAME = "mdm_app_db"
DB2_USER = "piyushs"
DB2_PASS = "Gen@$@321"

# --- Helper Function for Dates ---
def get_valid_date(prompt_text, default_date):
    while True:
        date_str = input(prompt_text).strip()
        if not date_str:
            return default_date 
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return date_str
        except ValueError:
            print("❌ Invalid format! Please use YYYY-MM-DD (e.g., 2026-04-08)\n")

def check_meter_status():
    print("\n⏳ Initializing system... Connecting to servers...")
    
    conn1 = None
    conn2 = None
    
    # ---------------------------------------------------------
    # 🚀 PRE-CONNECT TO BOTH SERVERS AT STARTUP
    # ---------------------------------------------------------
    try:
        conn1 = psycopg2.connect(host=DB1_HOST, port=DB1_PORT, dbname=DB1_NAME, user=DB1_USER, password=DB1_PASS)
        print("✅ Server 1 (Current Status) - Connected")
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to Server 1 -> {e}")

    try:
        conn2 = psycopg2.connect(host=DB2_HOST, port=DB2_PORT, dbname=DB2_NAME, user=DB2_USER, password=DB2_PASS)
        print("✅ Server 2 (All-Time Status) - Connected")
    except Exception as e:
        print(f"⚠️ Warning: Could not connect to Server 2 -> {e}")

    if not conn1 and not conn2:
        print("\n❌ CRITICAL: Both servers are down or unreachable. Exiting program.")
        sys.exit()

    # ---------------------------------------------------------
    # 🔄 MAIN INTERACTIVE LOOP
    # ---------------------------------------------------------
    try:
        while True:
            print("\n" + "="*60)
            print("🔍 MULTI-SERVER METER STATUS CHECKER (SEAMLESS MODE)")
            print("1. Current Status (Server 1 - public.jobscheduleslog)")
            print("2. All-Time Status (Server 2 - mdas.meter_rcdc_jobs)")
            print("3. Exit")
            print("="*60)
            
            choice = input("Select an option (1/2/3): ").strip()

            if choice == '3':
                print("Exiting program... Bye! 👋")
                break

            if choice not in ['1', '2']:
                print("❌ Invalid choice! Please type 1, 2, or 3.\n")
                continue

            # Check if the chosen server is actually connected
            active_conn = conn1 if choice == '1' else conn2
            if not active_conn:
                print(f"❌ Error: Server {choice} is currently offline. Please try the other option.")
                continue

            # --- DATE FILTERS ---
            print("\n📅 DATE FILTERS:")
            today_str = datetime.now().strftime('%Y-%m-%d')
            from_date = get_valid_date("👉 Enter FROM Date (YYYY-MM-DD) [Press Enter for 2026-04-08]: ", "2026-04-08")
            to_date = get_valid_date(f"👉 Enter TO Date (YYYY-MM-DD)   [Press Enter for Today]: ", today_str)

            # --- METER INPUT (Smart Paste for Excel/CSV) ---
            print("\n📟 METER INPUT:")
            meters_input = input("👉 Paste Meter ID(s) here (Spaces or Commas both work): ").strip()
            if not meters_input:
                print("❌ Meter ID cannot be empty!\n")
                continue
            
            # Super-smart parsing: splits by space, comma, or tab
            # Hum explicitly python script ke andar bhi sabko uppercase bana denge matching perfect karne ke liye
            meter_list = [m.strip().upper() for m in re.split(r'[,\s]+', meters_input) if m.strip()]

            print(f"\n⚡ Fetching data for {len(meter_list)} meter(s)...")
            print("-" * 60)

            cursor = None
            try:
                # Open cursor for this specific search
                cursor = active_conn.cursor()

                # ==========================================
                # RUN OPTION 1 (SERVER 1)
                # ==========================================
                if choice == '1':
                    # UPPER(TRIM()) to handle hidden spaces and case-sensitivity in DB
                    query = """
                        SELECT DISTINCT ON (UPPER(TRIM(meterid))) UPPER(TRIM(meterid)), status, jobstartdate 
                        FROM public.jobscheduleslog 
                        WHERE UPPER(mdmstaskname) LIKE 'RECONNECT%' 
                          AND UPPER(TRIM(meterid)) = ANY(%s)
                          AND completiondatetime >= %s 
                          AND completiondatetime <= %s 
                        ORDER BY UPPER(TRIM(meterid)), jobstartdate DESC
                    """
                    cursor.execute(query, (meter_list, from_date, f"{to_date}"))
                    results = cursor.fetchall()

                # ==========================================
                # RUN OPTION 2 (SERVER 2)
                # ==========================================
                elif choice == '2':
                    query = """
                        SELECT DISTINCT ON (UPPER(TRIM(meterid))) UPPER(TRIM(meterid)), jobstatus, id 
                        FROM mdas.meter_rcdc_jobs 
                        WHERE UPPER(payload) = 'CONNECT' 
                          AND UPPER(TRIM(meterid)) = ANY(%s)
                          AND createddate >= %s 
                          AND createddate <= %s 
                        ORDER BY UPPER(TRIM(meterid)), id DESC
                    """
                    cursor.execute(query, (meter_list, from_date, f"{to_date} 23:59:59"))
                    results = cursor.fetchall()

                # ==========================================
                # DISPLAY RESULTS
                # ==========================================
                found_meters = []
                if results:
                    for row in results:
                        m_id = str(row[0]).strip()
                        stat = str(row[1]).strip()
                        found_meters.append(m_id)
                        
                        if stat == '1':
                            print(f"✅ METER: {m_id:<15} | STATUS: CONNECTED")
                        else:
                            print(f"⏳ METER: {m_id:<15} | STATUS: PENDING (Code: {stat})")
                
                # Identify missing meters mathematically using Sets
                missing_meters = set(meter_list) - set(found_meters)
                for m in missing_meters:
                    print(f"❌ METER: {m:<15} | STATUS: NOT FOUND IN SELECTED DATE RANGE")
                    
                print("-" * 60)

            except psycopg2.Error as e:
                # Clear the error state of the connection so future queries still work smoothly
                active_conn.rollback()
                print(f"\n🔴 DATABASE ERROR: {e}")
            finally:
                # 🔒 Only close the CURSOR, keep the CONNECTION open for the next search!
                if cursor:
                    cursor.close()

    except KeyboardInterrupt:
        print("\n\nProgram manually interrupted. Closing connections... 👋")
    finally:
        # 🔌 This only runs when the user selects '3' (Exit) or forces close (Ctrl+C)
        if conn1:
            conn1.close()
        if conn2:
            conn2.close()
        print("🔌 All database connections closed successfully.")

if __name__ == "__main__":
    check_meter_status()