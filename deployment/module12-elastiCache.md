# Module 12: Caching with Amazon ElastiCache

## Overview
In this hands-on module you create an **Amazon ElastiCache** cache, connect to it from an EC2 instance, and see how much faster a cached request is than a database request. It takes about 15 minutes.

**What is a cache?** A cache is a small, very fast store that keeps recent answers in memory. An application checks the cache first. If the answer is there (a **cache hit**), it returns it right away. If not (a **cache miss**), it asks the slower database, then saves the answer in the cache for next time. This pattern is called **cache-aside**.

**What is ElastiCache?** A managed AWS service that runs the cache for you. This module uses **ElastiCache Serverless with Valkey**, an open-source in-memory data store that is compatible with Redis.

| Item | Value |
|------|-------|
| Cache | ElastiCache Serverless for Valkey, named `demo-cache` |
| Client | An Amazon Linux 2023 EC2 instance (`t2.micro` or `t3.micro`) |
| Network | The **default VPC** in your region |
| Time | About 15 minutes (the cache takes 2 to 3 minutes to start) |

> Use the **same AWS region** for every step. An ElastiCache cache has no public address, so it can only be reached from inside its VPC. That is why the client is an EC2 instance in the same VPC.

## Steps

### 1. Create two security groups
A **security group** is a firewall for a resource. You create one for the EC2 instance and one for the cache, and allow only the EC2 instance to reach the cache.

In the **VPC Console** → **Security groups** → **Create security group**. Create them in this order, both in the **default VPC**.

**First, the EC2 security group:**

| Field | Value |
|-------|-------|
| Security group name | `ec2-demo-sg` |
| Description | `EC2 demo client` |
| VPC | Default VPC |
| Inbound rule | Type **SSH**, Port `22`, Source **Anywhere-IPv4** (`0.0.0.0/0`) |
| Outbound rules | Leave the default |

> Allowing SSH from anywhere is acceptable only for this short lab, because it lets you connect with the browser-based EC2 Instance Connect. Delete the group during cleanup.

**Second, the cache security group:**

| Field | Value |
|-------|-------|
| Security group name | `cache-demo-sg` |
| Description | `ElastiCache demo` |
| VPC | Default VPC |
| Inbound rule | Type **Custom TCP**, Port `6379`, Source type **Custom**, Source `ec2-demo-sg` (select it from the list) |
| Outbound rules | Leave the default |

### 2. Create the cache
Open the **ElastiCache Console** → **Valkey caches** → **Create cache**.

| Field | Value |
|-------|-------|
| Deployment option | **Serverless** |
| Cache name | `demo-cache` |
| VPC | Default VPC |
| Subnets | **Select them yourself:** at least **2 subnets in different Availability Zones** |
| Security groups | `cache-demo-sg` (remove the default group from the list) |

To see the subnet and security group fields, expand **Customize default settings** (the connectivity section). Choosing a security group without also selecting subnets fails with the error `SubnetIds parameter is required when securityGroupIds are specified`.

Leave everything else at its default (encryption in transit stays on). Click **Create** and wait until the status is **Available** (2 to 3 minutes). Open the cache and copy the **Endpoint**, for example `demo-cache-xxxxxx.serverless.aps1.cache.amazonaws.com`.

> **The console shows the endpoint with `:6379` at the end. Remove that port** when you use it in the commands below, because the commands add the port themselves.

### 3. Launch an EC2 instance in the same VPC
Open the **EC2 Console** → **Launch instance**.

| Field | Value |
|-------|-------|
| Name | `cache-demo-ec2` |
| AMI | **Amazon Linux 2023** |
| Instance type | `t2.micro` or `t3.micro` (whichever is free-tier eligible) |
| Key pair | **Proceed without a key pair** (you will connect from the browser) |
| Network | Default VPC, with **Auto-assign public IP** enabled |
| Security group | **Select existing security group** → `ec2-demo-sg` |

Click **Launch instance**. When the instance state is **Running**, select it and click **Connect** → **EC2 Instance Connect** → **Connect**. A browser terminal opens.

### 4. Install the tools
In the EC2 terminal, install the Valkey/Redis command-line client and the Python library:

```bash
sudo dnf install -y redis6 python3-pip
pip3 install redis
```

### 5. Try the cache from the command line
Connect to the cache over TLS (ElastiCache Serverless requires encrypted connections). Replace `<cache-endpoint>` with your endpoint, without the port:

```bash
redis6-cli -h <cache-endpoint> -p 6379 --tls
```

A prompt like `demo-cache-xxxxxx...:6379>` appears. Type each command and press Enter:

| # | Command | Expected reply | What it shows |
|---|---------|----------------|---------------|
| 1 | `PING` | `PONG` | The connection works. |
| 2 | `SET product:101 "Wireless Headphones - Rs 2999"` | `OK` | Stores a value under a key. |
| 3 | `GET product:101` | `"Wireless Headphones - Rs 2999"` | Reads it back from memory. |
| 4 | `SET offer "50% OFF" EX 30` | `OK` | Stores a value that expires in 30 seconds. |
| 5 | `TTL offer` | `(integer) 2x` | **TTL** (time to live) is the countdown in seconds. |
| 6 | `INCR page_views` | `(integer) 1` | A live counter. |
| 7 | `INCR page_views` | `(integer) 2` | The counter goes up by one each time, safely, even with many clients. |
| 8 | Wait 30 seconds, then `GET offer` | `(nil)` | The key **expired by itself**, so old data cleans itself up. |

Type `exit` to leave the cache prompt.

### 6. See the speed difference
The commands above show how a cache works. This script shows **why it matters**: a slow database lookup (simulated with a 2 second delay) against a cache hit.

> **Check your prompt first.** You must be back at the normal shell prompt (`[ec2-user@ip-... ~]$`), not inside the cache prompt (`demo-cache-...:6379>`). If you are still in the cache prompt, type `exit` and press Enter. Otherwise shell commands such as `cat` fail with `ERR unknown command 'cat'`.

Create the script in the EC2 terminal. Paste this whole block (replace nothing, because the endpoint is passed as an argument):

```bash
cat > demo.py <<'EOF'
import sys
import time

import redis

# Usage: python3 demo.py <cache-endpoint>   (endpoint without the port)
r = redis.Redis(host=sys.argv[1], port=6379, ssl=True, decode_responses=True)


def slow_database(product_id):
    time.sleep(2)  # pretend the database takes 2 seconds
    return f"Product {product_id}: Wireless Headphones"


def get_product(product_id):
    start = time.perf_counter()
    data = r.get(f"product:{product_id}")
    if data:
        source = "CACHE   "
    else:
        data = slow_database(product_id)
        r.setex(f"product:{product_id}", 60, data)  # keep it for 60 seconds
        source = "DATABASE"
    print(f"{source} | {data} | {time.perf_counter() - start:.3f}s")


for _ in range(3):
    get_product(202)
EOF
```

> The closing `EOF` must start at the beginning of the line. If the pasted Python lines come out indented, use `nano demo.py` instead: paste the code, then press `Ctrl+O`, `Enter`, `Ctrl+X`.

Run it:

```bash
python3 demo.py <cache-endpoint>
```

Pass only the endpoint (no port, no extra options). If you already ran the script in the last 60 seconds, delete the stored key first so the first request is slow again:

```bash
redis6-cli -h <cache-endpoint> -p 6379 --tls DEL product:202
```

Expected output (times vary a little):

```
DATABASE | Product 202: Wireless Headphones | 2.004s
CACHE    | Product 202: Wireless Headphones | 0.002s
CACHE    | Product 202: Wireless Headphones | 0.001s
```

The first request takes about 2 seconds and the next ones take a few milliseconds. **That difference is the point of a cache.** Run the script again within 60 seconds and all three lines are `CACHE`, because the entry from the first run is still stored. To see the slow `DATABASE` line again, wait 60 seconds for the entry to expire or delete it with the `DEL` command above.

### 7. See it in CloudWatch
ElastiCache reports its activity automatically.

1. Open the **ElastiCache Console** → `demo-cache` → **Monitoring** tab.
2. Look at the hit and miss metrics, for example **CacheHits**, **CacheMisses** and **CacheHitRate**. Metrics can take a few minutes to appear.
3. You should see hits from your repeated reads and a miss from the first request.

A high hit rate means the cache is doing its job. A low one means the application is still going to the database most of the time.

## What You Learned
- A cache sits in front of a database to return repeated requests faster.
- **Cache-aside:** check the cache, on a miss read the database, then save the answer.
- **TTL** makes entries expire automatically, so stale data cleans itself up.
- Besides caching query results, ElastiCache is commonly used for counters, user sessions and leaderboards.
- ElastiCache is private to a VPC and encrypts connections with TLS.
- **CloudWatch** shows cache hits and misses, which tells you whether the cache is effective.

## Troubleshooting

| Problem | Fix |
|---------|-----|
| The `redis6-cli` or Python command hangs, then times out | The security group is almost always the cause. Check that the cache uses `cache-demo-sg`, that `cache-demo-sg` allows TCP `6379` from `ec2-demo-sg`, and that the EC2 instance uses `ec2-demo-sg` in the same VPC. |
| `SubnetIds parameter is required when securityGroupIds are specified` | Creating the cache with a security group needs subnets too. In **Customize default settings**, select at least 2 subnets in different Availability Zones, then create the cache again. |
| `Could not connect to Redis ... Name or service not known` | The endpoint is wrong. Use the cache endpoint without `:6379`. |
| Can't paste code into the browser terminal | Use `Ctrl+Shift+V` (or `Cmd+V` on Mac) instead of `Ctrl+V`, or right-click → **Paste**, and allow clipboard access if the browser asks. You can also run `nano demo.py`, paste only the Python code (not the `cat` and `EOF` lines), then save with `Ctrl+O`, `Enter`, `Ctrl+X`. |
| `NameError: name 'EOFcat' is not defined` when running `demo.py` | The file has leftover lines from pasting twice. Run `rm demo.py`, then create it again and paste the code only once. |
| The script shows only `CACHE` lines and never `DATABASE` | The key from an earlier run is still stored (60 second lifetime). Wait a minute or run `redis6-cli -h <cache-endpoint> -p 6379 --tls DEL product:202`. |
| Pasted text appears twice, for example `--tlsredis6-cli` | The browser terminal sometimes handles one paste as two. Clear the line (`Ctrl+C`) and try a single paste method: `Shift+Insert`, or right-click → **Paste**, without also using a keyboard shortcut. Test with `echo hello` first. If it still doubles, try another browser or type the script by hand in `nano demo.py`. |
| `redis6-cli: command not found` | Run `sudo dnf install -y redis6` again and check for errors. |
| `ModuleNotFoundError: No module named 'redis'` | Run `pip3 install redis` again. |
| EC2 Instance Connect fails to connect | The instance needs a public IP and `ec2-demo-sg` must allow SSH (port 22). Check **Auto-assign public IP** was enabled at launch. |

## Cleanup

> ElastiCache Serverless and EC2 are billed while they exist. Delete both when you finish.

1. **EC2 Console** → select `cache-demo-ec2` → **Instance state** → **Terminate instance**.
2. **ElastiCache Console** → select `demo-cache` → **Delete**, and wait until it is gone.
3. **VPC Console** → **Security groups** → delete `cache-demo-sg` first, then `ec2-demo-sg` (the cache group refers to the EC2 group, so it must go first).
