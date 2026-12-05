# ADB site

Site: https://www.americasdustbusters.com (WordPress)

## Internal links (verified on the live site Nov 11, 2026)
- Floor mats, logo mats, mops: /our-services/#floormats
- Tablecloths and linen: /our-services/#tablecloths · Napkins: /our-services/#napkins
- Kitchen towels and bar mops: /our-services/#towels
- Chef coats, butcher coats, aprons: /our-services/#chef-butcher · Sheets: /our-services/#sheets
- Every post: /contact-us/ (CTA) and /about-us/
- Do NOT link the /industry/... pages. They hold only a title and nothing links to them.
- No condo page exists yet. For condo posts, link /our-services/#floormats and add a note asking the owner to build one.
- Link earlier blog posts on related topics (get them from the published posts list in topics.md).

## Publishing
Queue to WordPress as drafts; the owner schedules (owner, Dec 5 2026).
- Posts are written Sunday for Mon, Wed, Fri. Post times: 9:00 AM Eastern, as -05:00 (EST) or -04:00 (EDT).
- After the checker passes, build the package with scripts/make_wp_package.py and upload the .json to Google Drive (info@adbheadquarters.com) folder "ADB Blog Queue/1 To Upload" (id 1KnU-0x4l3uSXfl7_dK9PmZ6g-59iO7v2) with create_file, contentMimeType application/json, disableConversionToGoogleType true.
- The Mac mini uploader turns each package into a WordPress DRAFT with the post date set (user adb-blog-bot, Contributor). It refuses packages with placeholders or a failed checker. Its log is "ADB Blog Queue/Uploader log.txt".
- The owner reviews in WordPress and clicks Schedule. Never set a post live or scheduled yourself.

## Known site issues (mention once, only if asked what else would help rankings)
Nov 2026 audit, re verified Nov 11, 2026:
- homepage has no H1
- 16 /industry/ pages that hold only a title and are linked from nowhere
- no LocalBusiness schema (only WebSite and Organization)
- 0% image alt text (0 of 26 on the homepage, 0 of 35 on services)
- a personal email in the Organization schema contactPoint
- the /blog/ page's title tag reads "Chef - Butcher - Apparel - Bar Towels - South Florida"
- no standalone floor mat, logo mat, linen or condo pages
Google Business Profiles: both were categorized "Laundromat"; primary category should be "Laundry service" (not re checked since Nov 10). Fixing that and adding real service pages will likely do more than any single post.
