# UmeshRaut.com

Public personal website: **https://umeshraut.com**.

This repository contains the website selected from the local `umeshraut.com/` folder. The previous UMEX application is removed from the current branch's file tree; prior Git history remains. The original PC workspace is preserved separately.

## Run and build

Requires Node.js 20 or newer. No dependency installation is needed.

```sh
npm run check
npm run dev
```

Open http://localhost:3000. The preview binds only to loopback. Set `PORT` to use a different local port.

```sh
npm run build
```

The build validates references across both pages and stylesheets and writes 12 public files into ignored `dist/`. Source documentation, preview scripts, hosting configuration, credentials and QA artifacts are not published.

## Current hosting

- Existing dedicated EC2: `ubuntu@13.232.164.76`, region `ap-south-1`; checkout `/home/ubuntu/umeshraut` contains this site at its root.
- Nginx serves `/var/www/umeshraut-site/current`, pointing to a versioned release in `releases/<git-commit>`.
- [deploy/nginx.conf](deploy/nginx.conf) serves public HTTPS without a password prompt. HTTP and www redirect to the apex; `/404.html` redirects home.
- Existing Let's Encrypt certificate, Certbot renewal timer and Nginx reload hook are retained. No new AWS resources or Amplify app were provisioned.
- The previous research app on this dedicated instance was stopped. The user requested removal of its code/runtime data from GitHub's current tree and this instance. The separate original UMEX server is excluded; PC files and prior Git history are retained.

### Website updates

Commit and push reviewed changes, then run only on this dedicated server:

```bash
set -euo pipefail
cd /home/ubuntu/umeshraut
test "$(git remote get-url origin)" = https://github.com/uddraut/umeshraut.com.git
test "$(git branch --show-current)" = main
test -z "$(git status --porcelain)"
git pull --ff-only origin main
npm run check
npm run build
UMESHRAUT_SITE_RELEASE="/var/www/umeshraut-site/releases/$(git rev-parse HEAD)"
sudo test ! -e "$UMESHRAUT_SITE_RELEASE"
sudo install -d -m 0755 "$UMESHRAUT_SITE_RELEASE"
sudo cp -R dist/. "$UMESHRAUT_SITE_RELEASE/"
sudo chown -R root:root "$UMESHRAUT_SITE_RELEASE"
sudo find "$UMESHRAUT_SITE_RELEASE" -type d -exec chmod 0755 {} +
sudo find "$UMESHRAUT_SITE_RELEASE" -type f -exec chmod 0644 {} +
sudo test ! -e /var/www/umeshraut-site/current.next
sudo ln -s "$UMESHRAUT_SITE_RELEASE" /var/www/umeshraut-site/current.next
sudo mv -T /var/www/umeshraut-site/current.next /var/www/umeshraut-site/current
curl --fail --silent --show-error -o /dev/null https://umeshraut.com/
```

An existing release directory must be inspected rather than overwritten. Content-only releases need no Nginx restart. Review Nginx changes separately, back up the active configuration, run `sudo nginx -t`, then reload. Keep earlier website releases for a reviewed rollback.

## Member login page - 16 December 2026

The header Login link opens `/login.html`, a standalone navy-and-gold page based on the supplied reference, using the existing market artwork and shared site navigation. Its styles are isolated in `login.css`; public insight and contact dialogs still use `app.js`.

The user selected page design only for this release. Sign-in fields and provider buttons are disabled and visibly marked as coming soon; registration and recovery show availability information. No credentials are accepted, stored or transmitted, and no account database, schema, OAuth integration or authenticated dashboard was added. Real member access remains a separate next step.

Local browser checks passed for navigation from the homepage, eight screen widths (320–1920px), unavailable sign-in controls, recovery/sign-up help, public insights, mobile menu and return navigation, with no runtime errors. JavaScript checks and the 12-file build passed.

## Verification - 15 December 2026

- Desktop header, hero content, feature cards and overview share a centered 1440px maximum width and equal side gutters. Cards allow text wrapping, and navigation switches to its compact layout below 1241px to avoid laptop overflow. Desktop/tablet/mobile previews from 390px to 1920px and the syntax/build checks passed for this change.
- Portrait styling now uses a plain white background with no building layer, frame, shadow or dark caption gradient; the original portrait image is unchanged.
- Portrait framing anchors the image at the top, with 20px of headroom and 12px side insets so the hair is not cropped on desktop or mobile.
- JavaScript checks and build passed locally and on Ubuntu/Node.js 22.22.1.
- 39 browser checks passed after correcting old QA assumptions about image count and awaiting the dialog-close event; no website behavior change was needed.
- Public HTTPS returned 200 without credentials. All 10 assets, desktop/390px layout, mobile menu/dialog, www and legacy-404 redirects passed, with no browser runtime errors.
- Research API and private/source paths are not served. TLS and the two-hostname certificate renewal dry run passed.
- Some local DNS resolvers retained the former server during propagation. Browser checks validated the correct domain certificate against the new IP.

## Scope and next work

This is a static website, without an application database or member authentication backend. Login is an explicitly labeled preview. Contact drafts stay in the visitor's browser and do not send email. Educational market articles are not live feeds; no live trading is provided. Real contact delivery and member authentication require separately requested work.

Images were recreated from the supplied visual reference; prompts are in [assets/IMAGE-PROMPTS.md](assets/IMAGE-PROMPTS.md). `amplify.yml` remains an optional build configuration and is not used by current EC2 hosting.
