// Keep the message list as a table and allow wide columns.
user_pref("mail.threadpane.listview", 1);
user_pref("mail.threadpane.table.horizontal_scroll", true);
// Default new folders to unthreaded and turn off the start page.
user_pref("mailnews.default_view_flags", 0);
user_pref("mailnews.start_page.enabled", false);
// Do not download full IMAP folders locally by default.
user_pref("mail.server.default.offline_download", false);
