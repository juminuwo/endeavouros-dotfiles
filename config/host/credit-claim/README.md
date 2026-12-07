# Credit claim

## First run

Keep the account's bearer token in `~/.config/credit-claim/token` and the claim endpoint in `~/.config/credit-claim/api_url`, readable only by the account owner. Keep account details and the dedicated browser profile outside Git.

Open the authenticated subscription page in Chrome, enable remote debugging at `chrome://inspect/#remote-debugging`, and run from the repo root:

```sh
cd config/host/credit-claim
node refresh-token.mjs --bootstrap-from-active-chrome
```

The bootstrap records the selected page in the private `page_url` file and seeds the dedicated profile. If the session expires, run `config/host/credit-claim/open-profile.sh` from the repo root, sign in, then close the window before retrying the service.

On MAIN, the full `./host-install` enables the claim and notification timers. To update these units independently, run `./host-install --user-unit` followed by their filenames. Enable the claim timer on the machine designated to run the daily claim. [Machine installation guide](../../../README.md#installation-by-machine)

Inspect the next claim and pending delivery failures with:

```sh
systemctl --user list-timers --all 'credit-claim*.timer'
journalctl --user -u credit-claim.service -u credit-claim-notify.service -n 50
```

To test the Discord delivery route, run `config/host/credit-claim/notify-failure.py --test`. It sends a labeled message. A manual start of `credit-claim.service` makes a real claim.

## Retry decisions

On 2026-09-11 the owner accepted a bounded retry of HTTP 522 based on observed cooldown behavior. A timed-out POST may already have succeeded, and server-side idempotency is unverified. The retry matrix is exercised by [the claim tests](tests/claim.test.sh).

Discord can receive the same notification twice if delivery succeeds and the notifier exits before recording its delivery marker.
