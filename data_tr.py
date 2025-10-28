    import mysql.connector
    import pandas as pd

    # ---  UPDATE THESE VALUES ---
    # You must replace these placeholders with your real RDS credentials

    DB_HOST = "your-rds-endpoint.cdqjxxxxxxx.us-east-1.rds.amazonaws.com"
    DB_USER = "admin"
    DB_PASS = "your-database-password"
    DB_NAME = "ecommerce"
    # ------------------------------

    def fetch_sales_data():
        """
        Connects to the RDS database, fetches all sales data, and displays it.
        """
        try:
            # 1. Establish the connection
            print("Connecting to the e-commerce database...")
            connection = mysql.connector.connect(
                host=DB_HOST,
                user=DB_USER,
                password=DB_PASS,
                database=DB_NAME
            )

            if connection.is_connected():
                print("Successfully connected!")

                # 2. Execute the query
                print("Fetching data from 'sales' table...")
                query = "SELECT * FROM sales;"

                # Use pandas to read SQL data directly into a DataFrame for nice formatting
                df = pd.read_sql(query, connection)

                # 3. Display the results
                if not df.empty:
                    print("\n---  E-commerce Sales Data ---")
                    print(df.to_string())  # .to_string() ensures it prints all rows/cols
                else:
                    print("No data found in the 'sales' table.")

        except mysql.connector.Error as e:
            print(f"\n❌ Error connecting to MySQL or fetching data: {e}")
            print("Please check your DB_HOST, DB_USER, and DB_PASS variables in the script.")

        finally:
            # 4. Close the connection
            if 'connection' in locals() and connection.is_connected():
                connection.close()
                print("\nDatabase connection closed.")

    if __name__ == "__main__":
        fetch_sales_data()
