import os
import logging
import azure.functions as func
from azure.cosmos import CosmosClient
import pyodbc

def main(req: func.HttpRequest) -> func.HttpResponse:
    logging.info("Migration started")

    # Cosmos DB connection
    endpoint = os.getenv("COSMOS_ENDPOINT")
    key = os.getenv("COSMOS_KEY")
    db_name = os.getenv("COSMOS_DB")
    container_name = os.getenv("COSMOS_CONTAINER")

    client = CosmosClient(endpoint, key)
    db = client.get_database_client(db_name)
    container = db.get_container_client(container_name)

    # SQL connection
    conn = pyodbc.connect(os.getenv("SQL_CONN_STR"))
    cursor = conn.cursor()

    total_products = 0
    total_tags = 0

    # Read all documents
    for item in container.query_items(
        query="SELECT * FROM c",
        enable_cross_partition_query=True
    ):
        # Insert product
        cursor.execute(
            "INSERT INTO Products (id, name, price, category) VALUES (?, ?, ?, ?)",
            item.get("id"), item.get("name"), item.get("price"), item.get("category")
        )
        total_products += 1

        # Insert tags
        tags = item.get("tags", [])
        for tag in tags:
            cursor.execute(
                "INSERT INTO ProductTags (productId, tag) VALUES (?, ?)",
                item.get("id"), tag
            )
            total_tags += 1

    conn.commit()
    cursor.close()
    conn.close()

    return func.HttpResponse(
        f"Migration completed: {total_products} products, {total_tags} tags",
        status_code=200
    )
