// Keep the message list as a table and allow wide columns.
user_pref("mail.threadpane.listview", 1);
user_pref("mail.threadpane.table.horizontal_scroll", true);
// Use Wide View layout (folder pane on the left, message pane full width below).
user_pref("mail.pane_config.dynamic", 1);
// Default new folders to unthreaded and turn off the start page.
user_pref("mailnews.default_view_flags", 0);
user_pref("mailnews.start_page.enabled", false);
// Do not download full IMAP folders locally by default.
user_pref("mail.server.default.offline_download", false);
// Reply above the quoted message by default.
user_pref("mail.identity.default.reply_on_top", 1);
// Sort global search results by date instead of relevance.
user_pref("gloda.facetview.sortby", 3);
// Start the calendar week on Monday, follow the system timezone, and use the new calendar dialog.
user_pref("calendar.week.start", 1);
user_pref("calendar.timezone.useSystemTimezone", true);
user_pref("calendar.dialogs.new.enabled", true);
// Do not ask to become the default mail client.
user_pref("mail.shell.checkDefaultClient", false);
