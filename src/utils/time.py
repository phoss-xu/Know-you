from datetime import datetime

def now_timestamp() -> int:
    return int(datetime.now().timestamp())