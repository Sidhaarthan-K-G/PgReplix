$(document).ready(function () {
     console.log("✅ Server Log JS loaded");

     const currentPath = window.location.pathname.replace(/\/$/, ""); 
     $('.nav-link').each(function () {
          const href = $(this).attr('href').replace(/\/$/, ""); 
          if (href === currentPath) {
               $(this).addClass('link-active');
          }
     });

     async function fetchSystemStats() {
          try {
               console.log("🔁 Calling /api/get_system_stats...");
               const res = await fetch("/api/get_system_stats");
               const json = await res.json();
               console.log("📥 Data received:", json);
               const tbody = $("#serverMetricsBody");
               tbody.empty(); 
               if (json.status !== "success" || !json.data || json.data.length === 0) {
                    tbody.append(`<tr><td colspan="5" class="text-center text-warning">⚠️ No data found</td></tr>`);
                    return;
               }
               json.data.forEach((server) => {
                    const name = server.server_name;
                    const d = server.data;
                    if (d.error) {
                         tbody.append(`
                              <tr>
                              <td>${name}</td>
                              <td colspan="4" class="text-danger">❌ Error: ${d.error}</td>
                              </tr>
                         `);
                    } else {
                         const cpu = d.cpu_usage_percent ?? "N/A";
                         const memory = `${d.used_memory_gb} GB / ${d.total_memory_gb} GB (${d.memory_usage_percent}GB)`;
                         const load = `
                              <table class="table table-sm table-bordered mb-0 text-white">
                                   <thead>
                                        <tr>
                                                  <th>Interval</th>
                                                  <th>Load</th>
                                        </tr>
                                   </thead>
                                   <tbody>
                                        <tr><td><strong>1 min</strong></td><td>${d.load_average["1min"]}</td></tr>
                                        <tr><td><strong>5 min</strong></td><td>${d.load_average["5min"]}</td></tr>
                                        <tr><td><strong>15 min</strong></td><td>${d.load_average["15min"]}</td></tr>
                                   </tbody>
                              </table>
                              `;
                         const total = d.hard_disk.total_gb ?? 0;
                         const available = d.hard_disk.available_gb ?? 0;
                         const used = (total - available).toFixed(2);

                         const disk = `
                              <table class="table table-sm table-bordered mb-0 text-white">
                                   <thead>
                                        <tr>
                                                  <th>Type</th>
                                                  <th>Value</th>
                                        </tr>
                                   </thead>
                                   <tbody>
                                        <tr><td><strong>Used</strong></td><td>${used} GB</td></tr>
                                        <tr><td><strong>Total</strong></td><td>${total} GB</td></tr>
                                        <tr><td><strong>Available</strong></td><td>${available} GB</td></tr>
                                   </tbody>
                              </table>
                         `;
                         const pgSize = `${d.postgresql_storage_gb} GB`;
                         tbody.append(`
                              <tr>
                              <td>${name}</td>
                              <td>${cpu}%</td>
                              <td>${memory}</td>
                              <td>${load}</td>
                              <td>${disk}</td>
                              <td>${pgSize}</td> 
                              </tr>
                         `);
                    }
               });
          } catch (err) {
               console.error("❌ Failed to fetch system stats:", err);
               const tbody = $("#serverMetricsBody");
               tbody.empty().append(`<tr><td colspan="5" class="text-center text-danger">❌ Failed to fetch data</td></tr>`);
          }
          setTimeout(fetchSystemStats, 10000); 
     }

     fetchSystemStats();
});
