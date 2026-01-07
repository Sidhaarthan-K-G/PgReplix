
import os
import traceback
from datetime import datetime
from fastapi import Body  
import asyncio
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse  
from fastapi.staticfiles import StaticFiles  
from fastapi.templating import Jinja2Templates
import requests  # type: ignore
from src.db import Execute, ClientSideDb
from src.pg_query_runner import PGQueryRunner
from fastapi.encoders import jsonable_encoder
from fastapi import APIRouter, HTTPException
from src.publication_db import RemotePublicationManager
from src.subscription_db import RemoteSubscriptionManager
from src.replicationconfiguration import RemoteReplicationConfigurator
from src.schemarestorer_db import AsyncSchemaBackupRestore
from src.dbrestorer import AsyncMegaBackupRestore
from src.error_log import AsyncErrorLogger
import httpx
from fastapi.concurrency import run_in_threadpool

app = FastAPI()
db_execute = Execute()
db = ClientSideDb(db_execute)
schema_restorer = AsyncSchemaBackupRestore()
full_restorer = AsyncMegaBackupRestore()
error_log = AsyncErrorLogger()
replication_configurator = RemoteReplicationConfigurator(db)
publication_manager = RemotePublicationManager(db)
subscription_manager = RemoteSubscriptionManager(db)

@app.on_event("startup")
async def startup():
    await db.connect_all_db()

@app.on_event("shutdown")
async def shutdown():
    await db_execute.close()

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    try:
        return templates.TemplateResponse("home.html", {"request": request})
    except Exception:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": "Failed to load home page"},
            status_code=500,
        )

@app.get("/publication", response_class=HTMLResponse)
async def publication(request: Request):
    try:
        return templates.TemplateResponse("publication.html", {"request": request})
    except Exception:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": "Failed to load publication page"},
            status_code=500,
        )

@app.get("/subscription", response_class=HTMLResponse)
async def subscription(request: Request):
    try:
        return templates.TemplateResponse("subscription.html", {"request": request})
    except Exception:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": "Failed to load subscription page"},
            status_code=500,
        )

@app.get("/slot", response_class=HTMLResponse)
async def slot_page(request: Request):
    try:
        return templates.TemplateResponse("slot.html", {"request": request})
    except Exception:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": "Failed to load slot page"},
            status_code=500,
        )

@app.get("/query", response_class=HTMLResponse)
async def query_page(request: Request):
    try:
        return templates.TemplateResponse("query.html", {"request": request})
    except Exception:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": "Failed to load query page"},
            status_code=500,
        )
    
@app.get("/serverlog", response_class=HTMLResponse)
async def server_page(request: Request):
    try:
        return templates.TemplateResponse("serverlog.html", {"request": request})
    except Exception:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": "Failed to load server log page"},
            status_code=500,
        )

@app.get("/api/get_replication")
async def get_replication():
    try:
        replication_data = await db.return_replication_details()
        return {"data": replication_data}  
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/save_replication")
async def save_replication(data: dict):
    try:
        await db.insert_replication_details(
            data.get("dbname"),
            data.get("replication_name"),
            data.get("machine_ip"),
            data.get("username"),
            data.get("password"),
            data.get("machine_name"),
            data.get("db_version"),
            data.get("progress"),
            data.get("server_ip"),
            data.get("live_data"),
            data.get("symbolic_link"),
        )
        return {"status": "success"}
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/delete_replication")
async def delete_replication(data: dict):
    try:
        dbname = data.get("dbname")
        replication_name = data.get("replication_name")
        if not dbname or not replication_name:
            return JSONResponse(
                content={
                    "status": "error",
                    "message": "Missing dbname or replication_name",
                },
                status_code=400,
            )
        deleted = await db.delete_replication_detail(dbname, replication_name)
        if deleted:
            return {"status": "success"}
        else:
            return JSONResponse(
                content={"status": "error", "message": "Deletion failed"},
                status_code=500,
            )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/update_replication_details")
async def update_replication_details(data: dict):
    try:
        success = await db.update_replication_details(
            data.get("dbname"),
            data.get("replication_name"),
            data.get("machine_ip"),
            data.get("username"),
            data.get("password"),
        )
        if success:
            return {"status": "success"}
        return JSONResponse(
            content={"status": "error", "message": "Update failed"}, status_code=400
        )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.get("/api/get_publication")
async def get_publication():
    try:
        publication_data = await db.return_publication_details()
        return {"data": publication_data}  
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/save_publication")
async def save_publication(data: dict):
    try:
        await db.insert_publication_details(
            data.get("dbname"),
            data.get("replication_name"),
            data.get("machine_ip"),
            data.get("username"),
            data.get("password"),
            data.get("machine_name"),
            data.get("symbolic_link"),
        )
        return {"status": "success"}
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/delete_publication")
async def delete_publication(data: dict):
    try:
        dbname = data.get("dbname")
        replication_name = data.get("replication_name")
        if not dbname or not replication_name:
            return JSONResponse(
                content={
                    "status": "error",
                    "message": "Missing dbname or replication_name",
                },
                status_code=400,
            )
        deleted = await db.delete_publication_detail(dbname, replication_name)
        if deleted:
            return {"status": "success"}
        else:
            return JSONResponse(
                content={"status": "error", "message": "Deletion failed"},
                status_code=500,
            )

    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.get("/api/get_subscription")
async def get_subscription():
    try:
        subscription_data = await db.return_subscription_details()
        return {"data": subscription_data}
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/save_subscription")
async def save_subscription(data: dict):
    try:
        server_ip = data.get("server_ip")
        await db.insert_subscription_details(
            data.get("dbname"),
            data.get("replication_name"),
            data.get("machine_ip"),
            data.get("username"),
            data.get("password"),
            data.get("machine_name"),
            data.get("live_data"),
            server_ip,  
        )
        return {"status": "success"}
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/delete_subscription")
async def delete_subscription(data: dict):
    try:
        dbname = data.get("dbname")
        replication_name = data.get("replication_name")
        if not dbname or not replication_name:
            return JSONResponse(
                content={
                    "status": "error",
                    "message": "Missing dbname or replication_name",
                },
                status_code=400,
            )
        deleted = await db.delete_subscription_detail(dbname, replication_name)
        if deleted:
            return {"status": "success"}
        else:
            return JSONResponse(
                content={"status": "error", "message": "Deletion failed"},
                status_code=500,
            )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.get("/api/get_servers")
async def get_servers():
    try:
        servers = await db.return_server_details()
        return servers
    except Exception as e:
        traceback.print_exc()   
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/get_slot_data")
async def get_slot_data(data: dict = Body(...)): 
    try:
        server_ip = data.get("server_ip")
        choice = int(data.get("choice", 1))
        if not server_ip:
            return {"error": "server_ip is required", "data": []}
        server_details = await db.fetch_slot_data_by_ip(server_ip)
        runner = PGQueryRunner()
        slot_data = runner.run_query(server_ip, choice)
        if slot_data is None:
            return {"error": "Failed to run query", "data": []}
        return {"data": slot_data, "server_details": server_details}
    except Exception as e:
        traceback.print_exc()
        return {"error": str(e), "data": []}

@app.post("/api/get_dbname")
async def get_dbname_by_ip(request: Request):
    try:
        data = await request.json()
        ip = data.get("ip")
        if not ip:
            return JSONResponse(
                content={"error": "IP address is required"}, status_code=400
            )
        dbnames = await db.return_dbname_by_ip(ip)
        return JSONResponse(
            content={"status": "success", "dbname": dbnames}, status_code=200
        )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "error": str(e)}, status_code=500
        )

@app.post("/api/return_query")
async def get_query_data(data: dict):
    try:
        server_ip = data.get("server_ip")
        db_name = data.get("db_name")
        if not server_ip or not db_name:
            return JSONResponse(
                content={
                    "status": "error",
                    "message": "Missing Server IP or Database name.",
                },
                status_code=400,
            )
        return {"status": "success", "message": "Server IP and Database received."}
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": "Internal server error"},
            status_code=500,
        )

@app.post("/api/get_query_processing")
async def get_query_processing(request: Request):
    try:
        data = await request.json()
        db_name = data.get("db")
        server_ip = data.get("server_ip")
        if not db_name or not server_ip:
            return JSONResponse(
                content={"status": "error", "message": "Missing db or server_ip"},
                status_code=400,
            )
        query_processing_data = await db.get_activity_with_usage(db_name, server_ip)
        return JSONResponse(
            content={"status": "success", "data": query_processing_data},
            status_code=200,
        )
    except Exception as e:
        traceback.print_exc()   
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/api/get_repeated_query")
async def get_repeated_query(request: Request):
    try:
        data = await request.json()
        ip = data.get("ip")
        db_name = data.get("db")
        hours = data.get("hours")
        print(f"db name: {db_name}")
        try:
            hours = int(hours)
        except (ValueError, TypeError):
            hours = 24 
        repeated_queries = await db.get_repeated_query(ip, db_name, hours)
        serialized_data = jsonable_encoder(repeated_queries)
        return JSONResponse(
            content={"status": "success", "data": serialized_data}, status_code=200
        )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )

@app.post("/run-publication-creation")
async def trigger_publication_creation():
    try:
        db_connection = {"pgreplix": Execute("pgreplix","100.86.202.27")}
        print("db_connection",db_connection)
        manager = RemotePublicationManager(db_connection)
        result = await manager.create_all_publications()
        print("result",result)
        return {"status": "success", "result": "result"}
    except Exception as e:
        await error_log.log("Publication Creation", traceback.format_exc())
        return {"status": "error", "detail": str(e)}

@app.post("/run-subscription-creation")
async def trigger_subscription_creation(request: Request):
    try:
        data = await request.json()
        db_connection = {"pgreplix": Execute("pgreplix")}
        manager = RemoteSubscriptionManager(db_connection)
        await manager.create_subscription(data)
        return {"status": "success"}
    except Exception as e:
        await error_log.log("Subscription Creation", traceback.format_exc())
        return {"status": "error", "detail": str(e)}

@app.post("/api/update_progress_data")
async def update_progress_data(request: Request):
    try:
        data = await request.json()
        rows_id = data["replication_ids"]
        if rows_id:
            updated_data = await db.get_update_progress_data(rows_id)
            return {"data": updated_data}
        else:
            return {"data": []}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "detail": str(e)}

@app.post("/run-replication-configuration")
async def trigger_replication_configuration(request: Request):
    try:
        replication_rows = await db.return_replication_details()
        if not replication_rows:
            return {
                "status": "error",
                "message": "No replication configurations found.",
            }
        updated_rows = []
        for row_data in replication_rows:
            replication_id = row_data.get("id")
            repl_name = row_data.get("replication_name")
            server_ip = row_data.get("server_ip")     
            machine_ip = row_data.get("machine_ip")    
            progress_str = row_data.get("progress", "0")
            try:
                progress = int(progress_str)
            except ValueError:
                progress = 0

            print(f"\n🚀 Starting replication setup for: {repl_name} [Progress = {progress}]")

            # ────────────────────────────────
            # Step 0: Check and handle overlayroot
            # ────────────────────────────────
            # if progress < 1:
            #     try:
            #         print("🧠 Checking overlayroot status...")
            #         base_url = f"http://{machine_ip}:8100"
            #         response = requests.get(f"{base_url}/status")
            #         overlay_status = response.json().get("status")

            #         if overlay_status == "on":
            #             print("🔌 Overlay is ON → Disabling...")
            #             disable_resp = requests.post(f"{base_url}/disable").json()
            #             print("🛑 Disabled overlay:", disable_resp)

            #             print("🔁 Rebooting target machine...")
            #             requests.post(f"{base_url}/reboot")

            #             print("⏳ Waiting 30s for reboot...")
            #             await asyncio.sleep(30)
            #         else:
            #             print("✅ Overlay is already OFF")

            #         await db.mark_progress_complete("1", replication_id)
            #         progress = 1
            #         print("✅ Progress updated to 1")

            #     except Exception:
            #         await error_log.log("Overlay Check/Reboot", traceback.format_exc())
            #         continue

            # ────────────────────────────────
            # Step 1: Replication Configuration
            # ────────────────────────────────
            if progress < 2:
                
                try:
                    print(f"🔧 Started Configuring replication for: {repl_name}")
                    await replication_configurator.update_postgresql_configuration(row_data)
                    await replication_configurator.update_pg_hba_configuration(row_data)
                    await replication_configurator.restart_postgresql(row_data)
                    await asyncio.sleep(5)
                    await db.mark_progress_complete("2", replication_id)
                    progress = 2
                    print(f"✅ Replication configuration completed for: {repl_name}")
                    print("progress updated to 2")
                except Exception:
                    await error_log.log("Replication Configuration", traceback.format_exc())
                    continue

            # ────────────────────────────────
            # Step 2: Publication
            # ────────────────────────────────
            if progress < 3:
                
                try:
                    print(f"📦 Creating publication for: {repl_name}")
                    await publication_manager.create_publication(row_data)
                    await asyncio.sleep(5)
                    await db.mark_progress_complete("3", replication_id)
                    progress = 3
                    print(f"✅ Publication created for: {repl_name}")   
                    print("progress updated to 3")
                except Exception:
                    await error_log.log("Publication", traceback.format_exc())
                    continue

            # ────────────────────────────────
            # Step 3: MEGA DB Download & Restore
            # ────────────────────────────────
            if progress < 4:
                try:
                    print(f"🔄 Starting schema/full restore for: {repl_name}")
                    dbname = row_data.get("dbname")
                    live_data = row_data.get("live_data", False)
                    print(f"Live data: {live_data}")
                    if not dbname:
                        await error_log.log("Backup / Upload", f"No dbname for '{repl_name}'")
                        continue
                    if not live_data:
                        print(f"📥 Downloading schema backup for: {repl_name}")
                        schema_restorer.dbname = dbname
                        schema_restorer.machine_ip = machine_ip
                        schema_restorer.server_ip = server_ip
                        await schema_restorer.run()
                        print(f"✅ Schema backup downloaded for: {repl_name}")
                    else:
                        print(f"📥 Downloading full backup for: {repl_name}")
                        full_restorer.dbname = dbname
                        full_restorer.machine_ip = machine_ip
                        full_restorer.server_ip = server_ip
                        await full_restorer.run()
                        print(f"✅ Full backup downloaded for: {repl_name}")
                    await asyncio.sleep(5)
                    await db.mark_progress_complete("4", replication_id)
                    progress = 4
                    print("progress updated to 4")
                except Exception:
                    await error_log.log("Schema/Full Restore", traceback.format_exc())
                    continue

            # ────────────────────────────────
            # Step 4: Subscription
            # ────────────────────────────────
            if progress < 5:
                try:
                    print(f"🔗 Creating subscription for: {repl_name}")
                    await subscription_manager.create_subscription(row_data)
                    await asyncio.sleep(5)
                    await db.mark_progress_complete("5", replication_id)
                    progress = 5
                    print(f"✅ Subscription created for: {repl_name}")
                    print("progress updated to 5")
                except Exception:
                    await error_log.log("Subscription", traceback.format_exc())
                    continue

            updated_rows.append({
                "replication_id": replication_id,
                "replication_name": repl_name,
                "progress": progress,
            })

            # ────────────────────────────────
            # Step 6: Final Cleanup (Reserved)
            # ────────────────────────────────
            # if progress == 5:
            #     try:
            #         print("🧹 Final cleanup (disable overlay → reboot → remove service)")
            #         base_url = f"http://{machine_ip}:8100"

            #         disable_resp = requests.post(f"{base_url}/enable").json()
            #         print("🛑 Disabled overlay:", disable_resp)

            #         requests.post(f"{base_url}/reboot")
            #         print("🔁 Rebooted target machine.")

            #         print("⏳ Waiting 30s after final reboot...")
            #         await asyncio.sleep(30)

            #         remove_resp = requests.post(f"{base_url}/remove").json()
            #         print("🗑️ Removed service:", remove_resp)

            #     except Exception:
            #         await error_log.log("Final Cleanup", traceback.format_exc())
            #         continue
        return {
            "status": "success",
            "message": "All replication setups processed successfully.",
            "updated": updated_rows,
        }
    except Exception:
        await error_log.log("General replication setup", traceback.format_exc())
        return {
            "status": "error",
            "detail": "Unhandled error occurred during replication setup.",
        }

@app.get("/api/get_system_stats")
async def get_system_stats():
    try:
        servers = await db.return_server_details()
        if not servers:
            return JSONResponse(
                content={"status": "error", "message": "No servers found"},
                status_code=404,
            )
        results = []
        async with httpx.AsyncClient(timeout=10.0) as client:
            for server in servers:
                server_name = server["server_name"]
                host = server["server_ip"].strip()
                url = f"http://{host}:8000/system-stats"
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    data = response.json()
                    results.append({"server_name": server_name, "data": data})
                except Exception as e:
                    traceback.print_exc()
                    results.append(
                        {"server_name": server_name, "data": {"error": str(e)}}
                    )
        return JSONResponse(
            content={"status": "success", "data": results}, status_code=200
        )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(
            content={"status": "error", "message": str(e)}, status_code=500
        )
