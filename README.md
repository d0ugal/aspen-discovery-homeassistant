# Aspen Discovery

A [Home Assistant](https://www.home-assistant.io/) integration for libraries whose catalogue runs on [Aspen Discovery](https://github.com/Aspen-Discovery/aspen-discovery). It shows what you have borrowed, when it is due back, and which holds are ready.

It is not made or endorsed by Aspen Discovery or any library. Some libraries [block it](#the-library-is-blocking-home-assistant).

> [!NOTE]
> **December 2026:** the library this was developed with now blocks it, along with any other app that is not a web browser. The latest version has only been tested against a stand-in for a library, and new features are on hold until access returns. It should still work with libraries that do not block it. If you use it with one, [please say how it goes](https://github.com/d0ugal/aspen-discovery-homeassistant/issues).

## What you can do with it

- Get reminded the evening before books are due
- See on a dashboard when a hold is ready to collect
- Renew everything automatically before it is due
- Keep track of several library cards, such as one for each child

## Installation

You need Home Assistant 2026.10 or later.

**With [HACS](https://hacs.xyz):** open HACS, choose **Custom repositories** from the menu, and add `https://github.com/d0ugal/aspen-discovery-homeassistant` as an integration. Then download **Aspen Discovery** and restart Home Assistant.

**By hand:** copy `custom_components/aspen_discovery` into the `custom_components` directory of your Home Assistant configuration, and restart Home Assistant.

## Setup

[Add the integration](https://my.home-assistant.io/redirect/config_flow_start/?domain=aspen_discovery), or go to **Settings > Devices & services > Add integration** and search for "Aspen Discovery". Add it again for each library card.

| Field | What to enter |
| --- | --- |
| Name | What to call the account. This becomes part of the entity IDs, so avoid full names |
| Library catalogue URL | The address where you sign in to your account, such as `https://catalogue.example.org` |
| Library card number | The number on your card |
| PIN or password | What you use to sign in to the catalogue |

To change the PIN, or the address if the library moves its catalogue, open the integration's menu and choose **Reconfigure**.

## Entities

| Entity | Type | What it shows |
| --- | --- | --- |
| Books checked out | Sensor | How many items you have |
| Books overdue | Sensor | How many of them are late |
| Next due date | Sensor | The earliest due date, with `items` (how many are due then) and `days_until` attributes. `days_until` is negative when something is overdue |
| Holds ready to collect | Sensor | How many are waiting for you at the library |
| Holds waiting | Sensor | How many you are still queueing for |
| Outstanding fines | Sensor | The amount owed, in the library's currency |
| Due dates | Calendar | Each item on the day it is due. Overdue items appear on today |

## Actions

### `aspen_discovery.renew_all`

Renews everything the library allows.

| Field | Required | What it does |
| --- | --- | --- |
| `config_entry_id` | No | The account to renew. Leave it out for all of them |

It can return the library's response for each account, which may include book titles. It fails with an error if any account could not be reached, after trying the others.

## Example automations

Remind me at 6pm the day before something is due. Replace the entity and the action with your own.

```yaml
automation:
  - alias: Library books due tomorrow
    triggers:
      - trigger: time
        at: "18:00:00"
    conditions:
      - condition: template
        value_template: "{{ state_attr('sensor.library_next_due_date', 'days_until') == 1 }}"
    actions:
      - action: notify.persistent_notification
        data:
          title: Library books
          message: "{{ state_attr('sensor.library_next_due_date', 'items') }} due back tomorrow"
```

Try to renew everything two days before something is due:

```yaml
automation:
  - alias: Renew library books
    triggers:
      - trigger: time
        at: "09:00:00"
    conditions:
      - condition: template
        value_template: "{{ state_attr('sensor.library_next_due_date', 'days_until') == 2 }}"
    actions:
      - action: aspen_discovery.renew_all
```

## How often it updates

Every 3 hours, or every 30 minutes after a failure. Renewing updates the account straight away. The days left change at midnight without contacting the library.

## Known limitations

- Only items from the library itself are included, not ebooks or audiobooks from services such as Libby.
- Holds are only counted. Their titles, pickup branch and collect-by date are not available yet.
- Some libraries do not provide due dates to the integration. The calendar and next due date are then unavailable.
- Single items cannot be renewed on their own.

## Privacy

Your card number and PIN are stored in Home Assistant and only sent to your library. Nothing is sent anywhere else. The sensors never include titles, but the calendar does.

## Troubleshooting

### The library is blocking Home Assistant

Some libraries put their catalogue behind a check that only web browsers can pass, such as Cloudflare's "Just a moment…" page. No request from Home Assistant can get through, whatever your card number and PIN. Sending the same headers as a browser does not help, as the check runs code in the browser itself.

Ask your library, or whoever hosts its catalogue, to allow access to the Aspen Discovery API. The integration checks every 3 hours and recovers by itself.

### Reporting a problem

[Open an issue](https://github.com/d0ugal/aspen-discovery-homeassistant/issues) and attach the diagnostics: open the integration under **Settings > Devices & services** and choose **Download diagnostics** from its menu. The integration's own section leaves out your name, card number, PIN, library and book titles. Home Assistant adds general details about your system, so check the file before posting it.

## Removal

Open the integration under **Settings > Devices & services**, and choose **Delete** from its menu. To remove its files as well, remove it in HACS, or delete the `custom_components/aspen_discovery` directory, and restart Home Assistant.

## Development

The tests run in a real Home Assistant core, against a stand-in for the library. You need [uv](https://docs.astral.sh/uv/), and Docker for the linter.

```sh
make test
make types  # mypy, in strict mode
make lint
```

[quality_scale.yaml](custom_components/aspen_discovery/quality_scale.yaml) tracks the integration against Home Assistant's [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/).
