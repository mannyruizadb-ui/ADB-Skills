# ADB Blog Uploader (Mac mini)

Puts each week's three blog posts into WordPress as **drafts** with their post dates already filled in. You review them on Sunday and click **Schedule**. WordPress publishes them on Monday, Wednesday and Friday by itself, so the Mac mini doesn't need to be on that week.

## The weekly flow
1. **Saturday:** research runs and your story questions arrive.
2. **Sunday ~1:40 PM:** all three posts are drafted, checked and dropped in Google Drive › `ADB Blog Queue/1 To Upload`.
3. **Within 15 minutes:** the Mac mini uploads them to WordPress as drafts and you get a Mac notification.
4. **Sunday evening:** in WordPress › Posts › Drafts, read each post, fix anything, then click **Schedule**. The date is already set. Nothing goes live until you click it.

## Safety
- The script only ever sends `status: draft`. The `adb-blog-bot` user is a Contributor, so WordPress itself blocks it from publishing or scheduling.
- It refuses any post that still has `[ADD ...]`, `[CONFIRM ...]` or `[FILL ...]`, that failed the checker, or that contains scripts. Those go to `3 Needs Fix`.
- If you edit a draft in WordPress, or schedule it, the script never overwrites it.
- The password lives only in the Mac's Keychain.

## Install (once, on the Mac mini)
1. Install **Google Drive for desktop** and sign in as **info@adbheadquarters.com**. Then make sure the `ADB Blog Queue` folder shows up in Finder under Google Drive › My Drive.
2. Copy this folder to the Mac mini, open Terminal, and run:
   `bash ~/Downloads/ADBBlogUploader/install.sh` (use wherever you saved it)
3. Paste the WordPress Application Password when asked. Typing is hidden.
4. If macOS asks whether python3 may access Google Drive files, click **Allow**.

## Where to look
- `ADB Blog Queue/Uploader log.txt` in Drive: one line per upload, skip or problem.
- `~/ADBBlogUploader/run.log` on the Mac mini: technical errors.
- To stop it: `bash uninstall.sh`.
