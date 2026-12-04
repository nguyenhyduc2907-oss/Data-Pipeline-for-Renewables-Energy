![alt text](image.png)
![alt text](image-1.png)
![alt text](image-2.png)
![alt text](image-3.png)
![alt text](image-4.png)
![alt text](image-5.png)
```python
from datetime import timedelta

default_args = {
    # 1. Ownership & Dependencies
    "owner": "hyduc",
    "depends_on_past": False,                 # False = runs even if the previous hour failed
    "wait_for_downstream": False,             # False = doesn't wait for downstream tasks from previous run

    # 2. Retries & Rate-Limit Protection
    "retries": 2,                             # Number of retry attempts before marking task Failed
    "retry_delay": timedelta(minutes=2),      # Initial wait time before the first retry
    "retry_exponential_backoff": True,        # Doubles wait time on each retry (2m -> 4m -> 8m)
    "max_retry_delay": timedelta(minutes=10), # Maximum wait time cap between retries

    # 3. Timeouts & Concurrency Limits
    "execution_timeout": timedelta(minutes=15), # Kills a single task attempt if it hangs too long
    "max_active_tis_per_dag": 1,              # Prevents overlapping instances of the same task

    # 4. Notifications & Callbacks (Optional)
    "email": ["you@example.com"],
    "email_on_failure": False,                # Set True only if SMTP is configured in Airflow
    "email_on_retry": False,
    # "on_failure_callback": notify_failure,  # Custom Python function (e.g., Slack/Discord webhook)
    # "on_success_callback": notify_success,
    # "on_retry_callback": notify_retry,
}

```
![alt text](image-6.png)
