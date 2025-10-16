#!/usr/bin/env python3
"""
Setup script for CASA ROM Product Database
This script checks prerequisites and sets up the project.
"""

# Auto-install required packages
import importlib.util
import sys

def install_package(package):
    try:
        importlib.import_module(package)
    except ImportError:
        print(f"Installing required package: {package}")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

# Standard libraries
import os
import subprocess
import platform
from pathlib import Path

# Base directory
BASE_DIR = Path("/Users/mohammad/Downloads/Product DB")

def check_python_version():
    """Check Python version"""
    print("Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("Error: Python 3.8+ is required")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def check_mysql():
    """Check MySQL availability"""
    print("\nChecking MySQL...")
    try:
        # Try to execute mysql --version
        result = subprocess.run(
            ["mysql", "--version"], 
            capture_output=True, 
            text=True,
            check=False
        )
        if result.returncode == 0:
            print(f"✓ MySQL detected: {result.stdout.strip()}")
            return True
        else:
            print("Error: MySQL not found or not in PATH")
            show_mysql_installation_instructions()
            return False
    except FileNotFoundError:
        print("Error: MySQL client not found")
        show_mysql_installation_instructions()
        return False

def show_mysql_installation_instructions():
    """Show MySQL installation instructions based on platform"""
    system = platform.system()
    
    print("\n=== MySQL Installation Instructions ===")
    
    if system == "Darwin":  # macOS
        print("For macOS:")
        print("1. Install Homebrew if not already installed:")
        print("   /bin/bash -c \"$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"")
        print("\n2. Install MySQL using Homebrew:")
        print("   brew install mysql")
        print("\n3. Start MySQL service:")
        print("   brew services start mysql")
        print("\n4. Secure MySQL installation (follow prompts):")
        print("   mysql_secure_installation")
        print("\nAlternatively, you can download MySQL from the official website:")
        print("https://dev.mysql.com/downloads/mysql/")
        
    elif system == "Windows":
        print("For Windows:")
        print("1. Download the MySQL Installer:")
        print("   https://dev.mysql.com/downloads/installer/")
        print("\n2. Run the installer and follow the installation wizard")
        print("\n3. Make sure to add MySQL to your PATH during installation")
        
    elif system == "Linux":
        print("For Ubuntu/Debian:")
        print("   sudo apt update")
        print("   sudo apt install mysql-server")
        print("   sudo systemctl start mysql")
        print("   sudo mysql_secure_installation")
        print("\nFor RedHat/Fedora/CentOS:")
        print("   sudo dnf install mysql-server")
        print("   sudo systemctl start mysqld")
        print("   sudo mysql_secure_installation")
        
    print("\nAfter installing MySQL, run this setup script again.")

def install_requirements():
    """Install Python requirements"""
    print("\nInstalling Python requirements...")
    requirements_file = BASE_DIR / "requirements.txt"
    
    if not requirements_file.exists():
        print(f"Error: Requirements file not found at {requirements_file}")
        return False
    
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(requirements_file)],
            check=True
        )
        print("✓ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error installing requirements: {e}")
        return False

def create_database():
    """Create MySQL database and schema"""
    print("\nSetting up database...")
    schema_file = BASE_DIR / "sql" / "schema.sql"
    proc_file = BASE_DIR / "sql" / "stored_procedures.sql"
    
    if not schema_file.exists():
        print(f"Error: Schema file not found at {schema_file}")
        return False
    
    if not proc_file.exists():
        print(f"Error: Stored procedures file not found at {proc_file}")
        return False
    
    # Create database
    print("Creating database (you may be prompted for MySQL password)...")
    
    # Get MySQL credentials from user
    mysql_user = input("Enter MySQL username (default: root): ") or "root"
    mysql_password = input("Enter MySQL password (leave empty for no password): ")
    
    # First, create database if it doesn't exist
    create_db_sql = "CREATE DATABASE IF NOT EXISTS product_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
    
    try:
        # Build MySQL command with or without password
        mysql_cmd_base = ["mysql", "-u", mysql_user]
        if mysql_password:
            mysql_cmd_base.extend([f"-p{mysql_password}"])
        
        # Create database
        print("Creating database...")
        subprocess.run(
            mysql_cmd_base + ["-e", create_db_sql],
            check=True
        )
        
        # Import schema - write to temporary file to avoid shell injection
        print("Importing schema...")
        with open("temp_schema_import.sql", "w") as f:
            f.write(f"USE product_db;\n")
            f.write(schema_file.read_text())
        
        subprocess.run(
            mysql_cmd_base + ["-e", f"source temp_schema_import.sql"],
            check=True
        )
        
        # Import stored procedures - write to temporary file to avoid shell injection
        print("Importing stored procedures...")
        with open("temp_procs_import.sql", "w") as f:
            f.write(f"USE product_db;\n")
            f.write(proc_file.read_text())
        
        subprocess.run(
            mysql_cmd_base + ["-e", f"source temp_procs_import.sql"],
            check=True
        )
        
        # Clean up temporary files
        os.remove("temp_schema_import.sql")
        os.remove("temp_procs_import.sql")
        
        # Update config files with connection info
        update_db_config(mysql_user, mysql_password)
        
        print("✓ Database setup successful")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error setting up database: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def update_db_config(user, password):
    """Update database configuration in scripts"""
    print("Updating database configuration in scripts...")
    
    # API configuration
    api_file = BASE_DIR / "api" / "app.py"
    if api_file.exists():
        content = api_file.read_text()
        # Simple string replacement for the database config function
        old_config = 'def get_db_config():\n    """Get database configuration"""\n    # In production, load this from env vars or config file\n    return {\n        "host": "localhost",\n        "user": "root",\n        "password": "",\n        "database": "product_db",\n    }'
        new_config = f'def get_db_config():\n    """Get database configuration"""\n    # In production, load this from env vars or config file\n    return {{\n        "host": "localhost",\n        "user": "{user}",\n        "password": "{password}",\n        "database": "product_db",\n    }}'
        
        # Replace the config
        updated_content = content.replace(old_config, new_config)
        api_file.write_text(updated_content)
    
    # Other scripts
    for script in ["order_parser.py", "load_embeddings.py"]:
        script_file = BASE_DIR / "scripts" / script
        if script_file.exists():
            content = script_file.read_text()
            # Simple string replacement for the database config function
            old_config = 'def get_db_config():\n    """Get database configuration"""\n    # In production, load this from env vars or config file\n    return {\n        "host": "localhost",\n        "user": "root",\n        "password": "",\n        "database": "product_db",\n    }'
            new_config = f'def get_db_config():\n    """Get database configuration"""\n    # In production, load this from env vars or config file\n    return {{\n        "host": "localhost",\n        "user": "{user}",\n        "password": "{password}",\n        "database": "product_db",\n    }}'
            
            # Replace the config
            updated_content = content.replace(old_config, new_config)
            script_file.write_text(updated_content)
    
    print("✓ Database configuration updated")

def process_catalog():
    """Process catalog data"""
    print("\nProcessing catalog data...")
    
    # Run ingest_excel.py
    print("Ingesting Excel catalog...")
    ingest_script = BASE_DIR / "scripts" / "ingest_excel.py"
    
    if not ingest_script.exists():
        print(f"Error: Ingest script not found at {ingest_script}")
        return False
    
    try:
        subprocess.run(
            [sys.executable, str(ingest_script)],
            check=True
        )
        print("✓ Excel catalog ingested successfully")
    except subprocess.CalledProcessError as e:
        print(f"Error ingesting Excel catalog: {e}")
        return False
    
    # Run generate_embeddings.py
    print("\nGenerating embeddings...")
    embeddings_script = BASE_DIR / "scripts" / "generate_embeddings.py"
    
    if not embeddings_script.exists():
        print(f"Error: Embeddings script not found at {embeddings_script}")
        return False
    
    try:
        subprocess.run(
            [sys.executable, str(embeddings_script)],
            check=True
        )
        print("✓ Embeddings generated successfully")
    except subprocess.CalledProcessError as e:
        print(f"Error generating embeddings: {e}")
        return False
    
    # Run load_embeddings.py
    print("\nLoading embeddings into database...")
    load_script = BASE_DIR / "scripts" / "load_embeddings.py"
    
    if not load_script.exists():
        print(f"Error: Load script not found at {load_script}")
        return False
    
    try:
        subprocess.run(
            [sys.executable, str(load_script)],
            check=True
        )
        print("✓ Embeddings loaded successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error loading embeddings: {e}")
        return False

def setup_sqlite_alternative():
    """Set up SQLite as an alternative when MySQL is not available"""
    print("\n=== Setting up SQLite Alternative ===")
    
    # Install SQLite adapter
    print("Installing SQLite adapter...")
    install_package("sqlite3")
    
    print("\nNOTE: This is a limited functionality mode.")
    print("The full system requires MySQL for stored procedures and vector search.")
    print("This SQLite version only allows basic catalog browsing.")
    
    # Modify API to use SQLite
    print("\nModifying API to use SQLite...")
    api_file = BASE_DIR / "api" / "app.py"
    if api_file.exists():
        with open(api_file, "r") as f:
            content = f.read()
        
        # Replace MySQL imports with SQLite
        content = content.replace(
            "import mysql.connector\nfrom mysql.connector.cursor import MySQLCursor",
            "import sqlite3"
        )
        
        # Replace database connection code
        content = content.replace(
            "def get_db_config():\n    \"\"\"Get database configuration\"\"\"\n    # In production, load this from env vars or config file\n    return {\n        \"host\": \"localhost\",\n        \"user\": \"root\",\n        \"password\": \"\",\n        \"database\": \"product_db\",\n    }",
            "def get_db_path():\n    \"\"\"Get SQLite database path\"\"\"\n    return str(Path(\"/Users/mohammad/Downloads/Product DB/product_db.sqlite\"))"
        )
        
        content = content.replace(
            "class DatabaseConnection:\n    \"\"\"Database connection context manager\"\"\"\n    \n    def __init__(self, config: Dict[str, Any]):\n        self.config = config\n        self.conn = None\n    \n    def __enter__(self):\n        self.conn = mysql.connector.connect(**self.config)\n        return self.conn\n    \n    def __exit__(self, exc_type, exc_val, exc_tb):\n        if self.conn:\n            self.conn.close()",
            "class DatabaseConnection:\n    \"\"\"Database connection context manager\"\"\"\n    \n    def __init__(self):\n        self.conn = None\n    \n    def __enter__(self):\n        self.conn = sqlite3.connect(get_db_path())\n        # Make sqlite return dictionaries\n        self.conn.row_factory = lambda c, r: {col[0]: r[idx] for idx, col in enumerate(c.description)}\n        return self.conn\n    \n    def __exit__(self, exc_type, exc_val, exc_tb):\n        if self.conn:\n            self.conn.close()"
        )
        
        # Write modified content
        with open(api_file, "w") as f:
            f.write(content)
    
    print("✓ SQLite setup complete")
    return True

def main():
    """Main setup function"""
    print("=== CASA ROM Product Database Setup ===")
    
    # Check prerequisites
    python_ok = check_python_version()
    mysql_ok = check_mysql()
    
    # Install Python requirements regardless of MySQL status
    req_ok = install_requirements()
    if not req_ok:
        print("\nError installing requirements. Setup aborted.")
        return
    
    # Process catalog data regardless of MySQL status
    catalog_ok = process_catalog()
    if not catalog_ok:
        print("\nError processing catalog. Setup incomplete.")
        return
        
    if not python_ok:
        print("\nPython version requirement not satisfied. Please install Python 3.8+.")
        return
    
    # Provide options if MySQL is not available
    if not mysql_ok:
        print("\nMySQL is not available. You have the following options:")
        print("1. Install MySQL and run this script again (recommended)")
        print("2. Set up with limited functionality using SQLite")
        print("3. Exit setup")
        
        choice = input("\nEnter your choice (1-3): ")
        
        if choice == "1":
            print("Please install MySQL and run this script again.")
            return
        elif choice == "2":
            sqlite_ok = setup_sqlite_alternative()
            if not sqlite_ok:
                print("\nError setting up SQLite alternative. Setup aborted.")
                return
        else:
            print("Setup aborted.")
            return
    else:
        # Create database if MySQL is available
        db_ok = create_database()
        if not db_ok:
            print("\nError setting up database. Setup aborted.")
            return
    
    print("\n=== Setup Complete ===")
    print("\nNext steps:")
    print("1. Start API server: python api/app.py")
    print("2. Test API functionality: python scripts/test_api.py")
    print("3. Import Postman collection for further testing")

if __name__ == "__main__":
    main()