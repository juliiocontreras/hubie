import datetime, os, time
print("TZ env:", os.environ.get("TZ"))
print("naive  :", datetime.datetime.now())
print("utc    :", datetime.datetime.now(datetime.timezone.utc))
print("local tz:", datetime.datetime.now().astimezone().tzinfo)
print("time.time:", time.time(), datetime.datetime.fromtimestamp(time.time()))
print("date cmd utc:", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))
