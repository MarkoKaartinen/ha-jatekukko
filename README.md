# Jätekukko Home Assistant Integration

A HACS custom integration that imports upcoming waste emptying dates from Jätekukko's Omakukko service. It creates a separate Home Assistant calendar for every emptying service.

## Features

- Omakukko sign-in through the Home Assistant user interface
- One calendar per emptying service
- Separate bio waste and mixed waste calendars, plus any other detected waste services
- Localized default calendar names. Finnish Home Assistant uses **Biojäte tyhjennys** and **Sekajäte tyhjennys**, while English uses **Bio waste emptying** and **Mixed waste emptying**
- Calendar names can be changed later in Home Assistant entity settings
- Read-only access: the integration never places orders or changes Jätekukko data

Invoices, service orders, and sensors are not included in the first version.

## Renewed Omakukko service

This integration uses Jätekukko's renewed Omakukko service. The renewed service launched on 18 August 2026, and old Omakukko credentials do not work with it. Existing customers need to create a new username and password on first sign-in using the customer number and invoice number from their latest Jätekukko invoice. See Jätekukko's [renewal instructions and sign-in information](https://jatekukko.fi/uudistus).

## Security

Credentials are stored in the Home Assistant config entry and are not written to logs or calendar events. They are sent only to Jätekukko over HTTPS. Protect your Home Assistant installation and backups because config entry files are not encrypted at rest by default.

## HACS installation

You need HACS installed in Home Assistant.

1. Open **HACS** → **Integrations** in Home Assistant.
2. Open the three-dot menu in the upper-right corner and select **Custom repositories**.
3. Enter `https://github.com/MarkoKaartinen/ha-jatekukko` in the **Repository** field, select **Integration** as the type, and select **Add**.
4. Close the dialog, search HACS for **Jätekukko**, and select **Download**.
5. Restart Home Assistant when prompted by HACS.
6. Open **Settings** → **Devices & services** → **Add integration** → **Jätekukko**.
7. Enter your Omakukko credentials. Calendar names can be changed later in Home Assistant entity settings.

## Configuration

To change the update interval, open **Settings** → **Devices & services** → **Jätekukko** → **Configure**. Choose one of the available intervals from the dropdown menu. The default is every 6 hours.

## Data source

The integration uses these authenticated, read-only Jätekukko API endpoints:

- `Users/login`
- `Customers/emptying-infos`
- `Customers/emptying-infos/{customer_number}/contracts`
- `Customers/contracts/{customer_number}/{contract_number}`

The contract's `nextEmptying` field provides the next emptying date, while `allEmptyings` provides the upcoming calendar dates.

## Development note

This project was developed with assistance from AI.
