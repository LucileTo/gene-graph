# Checks that the Neo4j database of the .env file can be reached.

import os

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

print(f"Connecting to Neo4j...\nURI: {NEO4J_URI}\nUser: {NEO4J_USER}")
try:
    with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as driver:
        driver.verify_connectivity()
    print("Connection successful.")
except Exception as error:
    print(f"Connection failed:\n{error}")
