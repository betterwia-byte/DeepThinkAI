function doPost(e) {
  SpreadsheetApp.getActiveSheet().appendRow([new Date(), e.parameter.prenom, e.parameter.email]);
  return ContentService.createTextOutput("ok");
}
