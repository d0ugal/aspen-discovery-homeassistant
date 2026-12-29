# Aspen Discovery Home Assistant Integration

A [Home Assistant](https://www.home-assistant.io/) integration for [Aspen Discovery](https://github.com/Aspen-Discovery/aspen-discovery) library management systems.

## Features

- **Sensors**: books checked out, books overdue, holds ready to collect, holds waiting, outstanding fines
- **Calendar**: due dates for each checked-out item
- **Service**: `aspen_discovery.renew_all` to renew all eligible checkouts, for one account or all of them. It can return the library's response, which may include book titles, and fails with an error if an account could not be reached
- **Multiple accounts**: add one entry per library account

## Installation

Install via [HACS](https://hacs.xyz/) or copy `custom_components/aspen_discovery` into your HA config directory.

## Configuration

Add the integration via **Settings → Devices & Services → Add Integration → Aspen Discovery**.

You will need:
- Your library catalogue URL (e.g. `https://catalog.yourlibrary.org`)
- Your library card number
- Your PIN / password

## Troubleshooting

### "The library is blocking Home Assistant"

Some libraries put their catalogue behind a check that only web browsers can pass, such as Cloudflare's "Just a moment…" page. No request from Home Assistant can get through, whatever your card number and PIN.

The integration does not try to get around this. Ask your library, or whoever hosts its catalogue, to allow access to the Aspen Discovery API. The integration checks every 3 hours and recovers by itself.

### Reporting a problem

Open the integration under **Settings → Devices & Services** and choose **Download diagnostics** from its menu. The integration's own section leaves out your name, card number, PIN, library and book titles. Home Assistant adds general details about your system, so check the file before posting it.
