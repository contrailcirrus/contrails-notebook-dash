const res = await fetch("https://storage.googleapis.com/contrailbench-public-data/v2/dashboards/benchmarks/bootstrapped.csv");
if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
process.stdout.write(await res.text());
