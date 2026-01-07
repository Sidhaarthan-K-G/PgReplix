import aiofiles
import traceback
from datetime import datetime


class AsyncErrorLogger:
     def __init__(self, log_file: str = "replication_step_errors.txt"):
          self.log_file = log_file

     async def log(self, function_name: str, error_traceback: str):
          timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
          log_entry = (
               f"[{timestamp}] ❌ ERROR in '{function_name}':\n"
               f"{error_traceback}\n" + "=" * 70 + "\n"
          )
          try:
               async with aiofiles.open(self.log_file, "a") as f:
                    await f.write(log_entry)
          except Exception as log_err:
               print("❌ Failed to write to error log:", str(log_err))
               print(traceback.format_exc())
