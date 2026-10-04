// One-time installer: downloads the Prosper licensing files from a pinned, unchangeable GitHub commit and writes them into this project.
var SRC = 'https://raw.githubusercontent.com/Celaris-dev1/Celaris-dev1.github.io/20ca2938c3d0fb8971fa66104d8ea7080dca2795/prosper-licensing/';
var NAMES = ['1_Core', '2_Orders', '3_Bank', '4_Fulfil', '5_Paystack', '6_Web', '7_Page'];

function install() {
  var files = NAMES.map(function (n) { return { name: n, type: 'SERVER_JS', source: UrlFetchApp.fetch(SRC + n + '.gs').getContentText() }; });
  files.push({ name: 'appsscript', type: 'JSON', source: UrlFetchApp.fetch(SRC + 'appsscript.json').getContentText() });
  var r = UrlFetchApp.fetch('https://script.googleapis.com/v1/projects/' + ScriptApp.getScriptId() + '/content', {
    method: 'put', contentType: 'application/json', muteHttpExceptions: true,
    headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() }, payload: JSON.stringify({ files: files })
  });
  var code = r.getResponseCode();
  Logger.log(code === 200 ? 'DONE. Reload this page: you will see ' + NAMES.length + ' new files. Now run setup.'
    : 'FAILED (' + code + '). ' + (code === 403 ? 'Turn on the Google Apps Script API at script.google.com/home/usersettings, then run install again. ' : '') + r.getContentText().slice(0, 300));
}
