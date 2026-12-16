function clean(v) { v = String(v || "").slice(0, 200); return /^[=+\-@]/.test(v) ? "'" + v : v; }
function doPost(e) {
  var p = e.parameter;
  if (p.website) return ContentService.createTextOutput("ok");            // honeypot
  if (p.consent !== "on") return ContentService.createTextOutput("consent required");
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(p.email || "")) return ContentService.createTextOutput("invalid");
  var lock = LockService.getScriptLock(); lock.waitLock(5000);
  try { SpreadsheetApp.getActiveSheet().appendRow([new Date(), clean(p.prenom), clean(p.email)]); }
  finally { lock.releaseLock(); }
  return ContentService.createTextOutput("ok");
}
