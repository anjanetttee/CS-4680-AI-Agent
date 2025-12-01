"""
Campaign Store for SQLite database operations.
Handles persistence of marketing campaigns.
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Optional, Dict, Any
import logging


class CampaignStore:
    """Manages SQLite database operations for marketing campaigns."""
    
    def __init__(self, db_path: str = "campaigns.db"):
        """
        Initialize the campaign store.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self._init_database()
    
    def _init_database(self):
        """Create the campaigns table if it doesn't exist."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS campaigns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            
            conn.commit()
            conn.close()
            self.logger.info("Database initialized successfully")
            
        except sqlite3.Error as e:
            self.logger.error(f"Database initialization error: {e}")
            raise RuntimeError(f"Failed to initialize database: {e}") from e
    
    def create_campaign(self, name: str, content: Dict[str, Any]) -> int:
        """
        Create a new campaign in the database.
        
        Args:
            name: Campaign name
            content: Campaign content dictionary
            
        Returns:
            ID of the created campaign
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Convert content dict to JSON string
            content_json = json.dumps(content, indent=2)
            created_at = datetime.now().isoformat()
            
            cursor.execute(
                "INSERT INTO campaigns (name, content, created_at) VALUES (?, ?, ?)",
                (name, content_json, created_at)
            )
            
            campaign_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            self.logger.info(f"Created campaign: {name} (ID: {campaign_id})")
            return campaign_id
            
        except sqlite3.IntegrityError as e:
            self.logger.error(f"Campaign name already exists: {name}")
            raise ValueError(f"Campaign '{name}' already exists") from e
        except sqlite3.Error as e:
            self.logger.error(f"Database error creating campaign: {e}")
            raise RuntimeError(f"Failed to create campaign: {e}") from e
    
    def get_campaign(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a campaign by name.
        
        Args:
            name: Campaign name
            
        Returns:
            Campaign dictionary with id, name, content, created_at, or None if not found
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT id, name, content, created_at FROM campaigns WHERE name = ?",
                (name,)
            )
            
            row = cursor.fetchone()
            conn.close()
            
            if row:
                campaign = {
                    'id': row[0],
                    'name': row[1],
                    'content': json.loads(row[2]),
                    'created_at': row[3]
                }
                self.logger.info(f"Retrieved campaign: {name}")
                return campaign
            else:
                self.logger.warning(f"Campaign not found: {name}")
                return None
                
        except sqlite3.Error as e:
            self.logger.error(f"Database error retrieving campaign: {e}")
            raise RuntimeError(f"Failed to retrieve campaign: {e}") from e
        except json.JSONDecodeError as e:
            self.logger.error(f"Error parsing campaign content JSON: {e}")
            raise RuntimeError(f"Invalid campaign content format: {e}") from e
    
    def list_campaigns(self) -> List[Dict[str, Any]]:
        """
        List all campaigns.
        
        Returns:
            List of campaign dictionaries with id, name, created_at
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT id, name, created_at FROM campaigns ORDER BY created_at DESC")
            rows = cursor.fetchall()
            conn.close()
            
            campaigns = [
                {
                    'id': row[0],
                    'name': row[1],
                    'created_at': row[2]
                }
                for row in rows
            ]
            
            self.logger.info(f"Listed {len(campaigns)} campaigns")
            return campaigns
            
        except sqlite3.Error as e:
            self.logger.error(f"Database error listing campaigns: {e}")
            raise RuntimeError(f"Failed to list campaigns: {e}") from e
    
    def delete_campaign(self, name: str) -> bool:
        """
        Delete a campaign by name.
        
        Args:
            name: Campaign name
            
        Returns:
            True if deleted, False if not found
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM campaigns WHERE name = ?", (name,))
            deleted = cursor.rowcount > 0
            
            conn.commit()
            conn.close()
            
            if deleted:
                self.logger.info(f"Deleted campaign: {name}")
            else:
                self.logger.warning(f"Campaign not found for deletion: {name}")
            
            return deleted
            
        except sqlite3.Error as e:
            self.logger.error(f"Database error deleting campaign: {e}")
            raise RuntimeError(f"Failed to delete campaign: {e}") from e

