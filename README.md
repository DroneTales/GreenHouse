# Greenhouse Controller for Apple Home

![License: GPL v3](https://img.shields.io/badge/license-GPL--3.0-blue)
![Platform: ESP32](https://img.shields.io/badge/platform-ESP32-informational)
![Connectivity: GSM](https://img.shields.io/badge/connectivity-GSM-informational)
![Sensors: DS18B20 x10](https://img.shields.io/badge/sensors-DS18B20%20x10-informational)
![Protocol: MQTT](https://img.shields.io/badge/protocol-MQTT-success)
![Apple Home: HomeKit](https://img.shields.io/badge/Apple%20Home-HomeKit-success)

Here you will find the firmware and schematic of a greenhouse controller compatible with Apple Home. Also, here are Python scripts for running the temperature logger and the temperature monitor web interface, which you can run on your home server. For any questions, welcome to my [Telegram channel](https://t.me/drone_tales).

<img width="1280" height="640" alt="Greenhouse controller installed in a greenhouse" src=".github/social-preview.png" />

**Components used**

- LilyGO T-A7608E-H or T-A7608SA-H board - 1 pc.
- DS18B20 temperature sensor - 1-10 pcs.
- 2N3906 transistor - 1 pc.
- 2N3904 transistor - 1 pc.
- 100 Ohm resistor - 1 pc.
- 1K resistor - 2 pcs.
- 4.7K resistor - 1 pc.
- 47K resistor - 1 pc.
- 6300 µF x 6.3 V electrolytic capacitor - 1 pc.
- 18650 Li-Ion battery - 1 pc.
- GSM antenna - 1 pc. (usually supplied with the board)
- micro SD card - 1 pc.
- SIM card - 1 pc.

**Arduino libraries used**

- esp32 by Espressif Systems (board) 3.3.8
- esp32-ds18b20 2.0.3
- TinyGsmClient 0.12.0
- PubSubClient 2.8

**Arduino IDE settings**

- Board: ESP32 WROVER Kit (all versions)
- CPU Frequency: 80MHz (WiFi/BT)
- Core Debug Level: None
- Erase All Flash Before Sketch Upload: Disabled
- Flash frequency: 80Mhz
- Flash Mode: QIO
- Flash Size: 4MB (32Mb)
- Partition Scheme: Huge APP (3MB No OTA/1MB SPIFFS)
- PSRAM: Enabled
- Upload Speed: 921600

### Videos

Videos about the project and the LilyGO T-A7608 board it is built on:

1. [LilyGO T-A7608: Review](https://youtu.be/JxSNvNz6jSI) — a short overview of the board: what it offers, what is on it, and why it fits battery-powered projects.
2. [Apple Home: Greenhouse Automation — Temperature Sensors](https://youtu.be/uI6T5WbGyaI) — building the greenhouse thermometer: several DS18B20 sensors, readings over MQTT, and the result in the Home app. Thanks to MQTT, the same sensor works with any smart home system.
3. [Greenhouse Automation: A Simple Temperature Logger in Python](https://youtu.be/oN40YZYOlQM) — the Python side: receiving readings over MQTT, storing them, and building the temperature charts described in section 5.
4. [Greenhouse Automation: Revisiting the Temperature Sensor](https://youtu.be/m2ra7Hd8Usc) — a follow-up after two months in a real greenhouse: battery life on a power bank, how the readings held up, and what was changed.
5. [LilyGO T-A7608 in Real Projects: What You Need to Know](https://youtu.be/lgLiPBXyMR4) — power and battery behaviour, deep sleep, and the practical details worth knowing before building a standalone device.

## 1. Preparing the home network

I assume you already have a configured and working **HomeBridge** on your network. You will also need an MQTT broker running on your home server. Follow [these](https://github.com/DroneTales/VideoDoorbell) instructions to install and configure the Mosquitto MQTT broker. I also assume you are familiar with the settings of your home modem or router and are able to configure it.

### 1.1. Checking your IP address

First we must determine the type of your external IP address. There are three types of external IP addresses: static white, dynamic white, and grey IP address. The term **white** means that the IP address assigned to your modem or router is the same IP address that is visible from the Internet. The term **grey** means that the IP address assigned to your modem or router differs from the one visible from the Internet (because your device is behind your ISP's NAT). I am sure that if you have a white external IP address, you definitely know about it, because obtaining such an address requires an agreement with your provider and a monthly payment for this service. In this case, you can safely skip the parts about grey addresses.

Now we need to check the type of your external IP address. To do this, go to the web interface of your modem or router (hereinafter I will call this device the router) and look at what address was assigned to it by your Internet provider. Usually, this information can be found on the "Status" page. If you connected to your router via SSH, run the following commands to view the assigned IP address.

`cat /tmp/dhcp.leases`  
`ip addr show or ifconfig`  
`ip neigh`  
`arp -an`

The exact commands depend on your router firmware. But if you work with it via SSH, I can safely assume you know how to view the IP address. Once you have found the assigned IP address, open [this](https://www.myip.com) page to find out which IP address is seen from the outside.

If the addresses match (on the page you see the same IP as on your router), then you have a white external IP address, which is very good. If the IP addresses do not match, then you have a grey IP address and a little more work will be required to set up external access.

Now, if you have a white external IP and you are not sure whether it is static or dynamic, perform the following steps to find out the exact type of your external IP address:

- Remember (or write down) the current IP address.
- **Turn off** your router.
- Wait a few minutes.
- **Turn on** your router.
- Check the assigned IP address.

You may need to turn the modem off and on several times in order for the provider to change the assigned IP address. If the IP address does not change, then you have a static external IP address. If it changes, then it is dynamic.

#### 1.1.1. Static white IP

If you have a static white external IP, then no special actions are needed.

#### 1.1.2. Dynamic white IP

If you have a dynamic white external IP, you will need to configure a DynDNS service on your router. Follow the instructions for your router and the selected DynDNS server to configure it.

#### 1.1.3. Grey IP

This is the worst option. You will need to configure a **tunnel** so that you can connect to your home network from the Internet. Since we will later use **Cloudflare** as the DNS server, I recommend using a **Cloudflare tunnel**. Instructions for setting up the tunnel can be found [here](https://developers.cloudflare.com/tunnel/). However, before proceeding to the tunnel settings, read the following parts about the domain name.

### 1.2. Obtaining a domain name

If you already own a domain name, you can skip this part. However, I recommend transferring your domain to Cloudflare because we will use CloudFlare as a DNS proxy to protect your home network from the outside world.

If you do not own a domain name (for simplicity, a domain) and you have an external white static or grey external IP address, then you need to purchase a domain. There are plenty of services that provide domain name registration services, but personally I use two: Namecheap and Cloudflare. For this project it will be better if you register the domain name through Cloudflare, then you will not have to transfer it to Cloudflare later.

If you have a dynamic white external IP address, then the domain name will be provided by the DynDNS service. However, it is better to refer to the terms of service of your DynDNS service for details.

Further I will assume that you have purchased or transferred your domain to Cloudflare. If you use DynDNS, you can skip everything related to Cloudflare below.

### 1.3. Configuring DNS records

Unfortunately, if you have a dynamic external IP and you use a DynDNS service, then in most cases you will not be able to create subdomains: your domain name will look like mygreenhouse.dyndns.com or something similar. In other cases (static white or grey IP), you will be able to create subdomains and we will do this to separate the chart and protect the home network.

Now we will create two subdomains: **chart** and **broker**. The first will be used to access the temperature chart web interface, and the second to access the MQTT broker. Open the domain control panel on Cloudflare (or another domain registrar you use). Add two **A** records. Suppose your domain name is **greenhouse.home** and your external IP is **20.22.24.26**. Then the first **A** record will look like:

`A  chart.greenhouse.home  20.22.24.26`

Some DNS servers (more precisely, their control panels) use reverse notation (which, in fact, is correct):

`A  home.greenhouse.chart  20.22.24.26`

In any case, add the second **A** record for the **broker** subdomain:

`A  broker.greenhouse.home 20.22.24.26`

or

`A  home.greenhouse.broker  20.22.24.26`

If you use Cloudflare with a static IP address, configure the first subdomain (chart) as **Proxied**. If you have a grey external IP, follow the Cloudflare tunnel setup instructions. **Do not forget to open HTTP (80), HTTPS (443), and MQTT ports in the tunnel settings.** You can use the standard MQTT port (1883), but it would be better if you use a different port, for example 23543. A different port only avoids casual scans; the MQTT traffic is still unencrypted, see the security warning in 1.4.

### 1.4. Configuring port forwarding

If you are using a CloudFlare tunnel, skip this part. Otherwise, you need to configure port forwarding on your router so that the greenhouse controller can send data to your MQTT broker and so that you have access to the web interface. To do this, go to your router settings and find the section called "Port Forwarding" or "Port Mapping". Add the following three rules as shown in the table below:

| Comment |  Local IP    | Start port | End port | Protocol | Remote IP    | Start  port |   End port  |
|:-------:|:------------:|:----------:|:--------:|:--------:|:------------:|:-----------:|:-----------:|
|  MQTT   | <homebridge> |   1883     |   1883   |   TCP    |              | <mqtt_port> | <mqtt_port> |
|  HTTP   | <homebridge> |    80      |    80    |   TCP    |              |      80     |      80     |
|  HTTPS  | <homebridge> |    443     |    443   |   TCP    |              |     443     |     443     |

Where *<homebridge>* is the IP address of your HomeBridge server (say, *192.168.0.112*), and *<mqtt_port>* is the MQTT broker port that you decided to expose to the outside. It can be either the standard MQTT port, 1883, or any other one you like. For example: *23543*.

**I repeat: port forwarding only needs to be configured if you have a white static or white dynamic external IP address. If you have a grey external IP address, then all settings must be made in the Cloudflare tunnel client and server. Refer to the Cloudflare tunnel setup instructions for details.**

**Security warning.** MQTT traffic is not encrypted: the broker username, password and all sensor data are sent in clear text. A non-standard external port only makes casual scanning less likely; it does not protect the connection. Keep the MQTT port closed while the controller is not in use, and do not expose it longer than necessary. The controller and the local MQTT clients are expected to run on a trusted home network.

### 1.5. Verification

It is time to check your settings and the ability to access your server from outside. This check does not guarantee that your *HomeBridge* server is accessible; it only checks your *router*. This will help make sure that DNS is configured correctly. So, open a terminal (or command prompt on Windows) and run the following command:

`ping <your_domain_name>`

where *<your_domain_name>* is the name of your subdomain, for example:

`ping chart.greenhouse.home`  
`ping broker.greenhouse.home`

You should see something like this:

```
64 bytes from 20.22.24.26: icmp_seq=0 ttl=64 time=3.963 ms
64 bytes from 20.22.24.26: icmp_seq=1 ttl=64 time=4.059 ms
```

(Of course, instead of 20.22.24.26, you should see your IP address.). If instead you see something like:

```
Request timeout for icmp_seq 0
Request timeout for icmp_seq 1
Request timeout for icmp_seq 2
```

then something is wrong with your DNS server or IP settings (maybe it is **grey** or **behind NAT**?).

## 2. Determining temperature sensor addresses

Now we need to find out the addresses of the temperature sensors so that we can identify them in HomeBridge. This is not necessary if you have only one sensor, but if you have several, then this is a very important step. For example, I have 4 sensors: 3 inside the greenhouse and 1 outside. Two of the inside ones are located near the doors. And one is in the center of the greenhouse. In order to know which one is where, I need to know the address of each. Then I mark them with colored labels (for example, heat shrink tubing). The firmware supports **up to 10** temperature sensors.

### 2.1. Assembling the device

Before continuing, we must assemble the device. Use the schematic and board view from the *wiring* folder. The capacitor C1 is labelled `6300mF` in the schematic; read it as **6300 µF**. After assembly, connect the GSM antenna and do not disconnect it. Turning on the device without a connected GSM antenna may damage the GSM modem.

If desired, you can use any ESP32-based board to determine the addresses of the temperature sensors, but I will assume that you will use the controller board.

### 2.2. Using the FindSensors sketch

Now open the **FindSensors** sketch in Arduino IDE and flash your board. After that, connect the first sensor and connect the board. Open Serial Monitor in Arduino IDE. If everything is assembled correctly, you will see the address of the connected sensor. Write down this address and mark the sensor in some way.

This is how I did it: when the sensor address was found, I wrote it down and marked the sensor with colored heat shrink tubing. As a result, I got a table like this:

9666714504207294760 - Black  
18437195502557880616 - White  
290801794589212200 - Red  
16791709353807948072 - Green

## 3. Configuring HomeBridge

We have completed all the necessary preparations and everything looks like it is working as it should. We also now have a list of temperature sensors. Now we need to prepare HomeBridge to receive data from the greenhouse controller. To do this, open the web interface of your HomeBridge, switch to the *Plugins* page, find and install the **Homebridge MQTTThing** plugin. Do not worry, it is fully compatible with the latest versions of HomeBridge.

After installing the plugin, go to the JSON Config page. Find the *"accessories"* section in the configuration file. If there is no such section there, add it at the very end of the configuration file (do not forget to add a comma after the previous section):

```
"accessories": [
]
```

If such a section already exists, then add the following configuration immediately after the last accessory in this section (do not forget the comma!). If you just created this section, then add the configurations between the curly braces (I assume you have 4 sensors. Modify the configuration as needed).

```
{
    "accessory": "mqttthing",
    "type": "temperatureSensor",
    "name": "Outside",
    "manufacturer": "DroneTales",
    "model": "DS18B20",
    "firmwareRevision": "2.0",
    "serialNumber": "0_Black_966671",
    "minTemperature": -50,
    "maxTemperature": 60,
    "username": "mqtt_user_name",
    "password": "mqtt_password",
    "integerValue": true,
    "logMqtt": true,
    "topics": {
        "getBatteryLevel": "greenhouse/battery",
        "getStatusLowBattery": {
            "topic": "greenhouse/battery",
            "apply": "return message <= 20 ? true : false;"
        },
        "getCurrentTemperature": {
            "topic": "greenhouse/sensors/0",
            "apply": "if (!isNaN(message)) return message;"
        },
        "getStatusActive": {
            "topic": "greenhouse/sensors/0",
            "apply": "return isNaN(message) ? 0 : 1;"
        }
    }
},
{
    "accessory": "mqttthing",
    "type": "temperatureSensor",
    "name": "Zone 1",
    "manufacturer": "DroneTales",
    "model": "DS18B20",
    "firmwareRevision": "2.0",
    "serialNumber": "1_White_184371",
    "minTemperature": -50,
    "maxTemperature": 60,
    "username": "mqtt_user_name",
    "password": "mqtt_password",
    "integerValue": true,
    "logMqtt": true,
    "topics": {
        "getBatteryLevel": "greenhouse/battery",
        "getStatusLowBattery": {
            "topic": "greenhouse/battery",
            "apply": "return message <= 20 ? true : false;"
        },
        "getCurrentTemperature": {
            "topic": "greenhouse/sensors/1",
            "apply": "if (!isNaN(message)) return message;"
        },
        "getStatusActive": {
            "topic": "greenhouse/sensors/1",
            "apply": "return isNaN(message) ? 0 : 1;"
        }
    }
},
{
    "accessory": "mqttthing",
    "type": "temperatureSensor",
    "name": "Zone 2",
    "manufacturer": "DroneTales",
    "model": "DS18B20",
    "firmwareRevision": "2.0",
    "serialNumber": "2_Red_290801",
    "minTemperature": -50,
    "maxTemperature": 60,
    "username": "mqtt_user_name",
    "password": "mqtt_password",
    "integerValue": true,
    "logMqtt": true,
    "topics": {
        "getBatteryLevel": "greenhouse/battery",
        "getStatusLowBattery": {
            "topic": "greenhouse/battery",
            "apply": "return message <= 20 ? true : false;"
        },
        "getCurrentTemperature": {
            "topic": "greenhouse/sensors/2",
            "apply": "if (!isNaN(message)) return message;"
        },
        "getStatusActive": {
            "topic": "greenhouse/sensors/2",
            "apply": "return isNaN(message) ? 0 : 1;"
        }
    }
},
{
    "accessory": "mqttthing",
    "type": "temperatureSensor",
    "name": "Zone 3",
    "manufacturer": "DroneTales",
    "model": "DS18B20",
    "firmwareRevision": "2.0",
    "serialNumber": "3_Green_167917",
    "minTemperature": -50,
    "maxTemperature": 60,
    "username": "mqtt_user_name",
    "password": "mqtt_password",
    "integerValue": true,
    "logMqtt": true,
    "topics": {
        "getBatteryLevel": "greenhouse/battery",
        "getStatusLowBattery": {
            "topic": "greenhouse/battery",
            "apply": "return message <= 20 ? true : false;"
        },
        "getCurrentTemperature": {
            "topic": "greenhouse/sensors/3",
            "apply": "if (!isNaN(message)) return message;"
        },
        "getStatusActive": {
            "topic": "greenhouse/sensors/3",
            "apply": "return isNaN(message) ? 0 : 1;"
        }
    }
}
```

I have provided such a long configuration so that you can understand how it is structured. Replace *mqtt_user_name* with the username of your MQTT broker, and *mqtt_password* with the password. The *"name"* parameter is the default sensor name that will appear in the Home app after adding the sensors. You can use any name, but I prefer to use neutral names and then rename the sensors in the Home app. Pay attention to the *"serialNumber"* parameter. I formed it according to the following algorithm: *ID_sensor_color_first_6_digits_of_sensor_address*. This allows you to identify the sensor in the Home app and give it a meaningful name depending on the sensor location. The *"topic"* parameter must end with the sensor sequence number (0, 1, 2, 3, etc.). I hope this is clear.

Save the configuration and restart HomeBridge. If everything is done correctly, then after restarting HomeBridge you will see the temperature sensors in the Home app. You do not need to add them manually; they will appear automatically.

## 4. Flashing the greenhouse controller

Open the *GreenHouse.ino* sketch and flash the board. After that, connect all sensors. **Do not forget about the GSM antenna!** Connect the 18650 battery. Connect external power (if required) to the USB-C port. **Do not power the board on yet** — it needs the SD card with the configuration file first, see 4.1 and 4.2.

### 4.1. Preparing the SD card

Now you will need a micro SD card. The card is used to store GSM, MQTT, and temperature sensor settings. Format the card as **FAT32** and copy the *config.txt* file to it. The file must be located in the root of the card's file system.

### 4.2. Updating the configuration file

Now you must modify the configuration file for your parameters. Open it in any text editor (make sure that the selected text editor can save the file as plain text in ASCII encoding). You will see the contents of the file as shown below:

```
[Board]
ShortSleep=120000000
LongSleep=900000000

[GPRS]
APN=mts
UserName=mts
Password=mts
PIN=1234

[MQTT]
Server=mqtt.server.name
Port=1883
UserName=mqtt_user_name
Password=mqtt_password
ClientID=GreenHouse

[Sensors]
Count=4
Address_0=9666714504207294760
Address_1=18437195502557880616
Address_2=290801794589212200
Address_3=16791709353807948072
```

#### 4.2.1. Board section

This section has only two parameters: **ShortSleep** and **LongSleep**. The **ShortSleep** parameter specifies the sleep time in microseconds that is used if the board could not send data to the server. If data sending was unsuccessful, the board will sleep for this period of time. The default value is 2 minutes. The **LongSleep** parameter is the sleep time in microseconds that is used when data was successfully transmitted. The default value is 15 minutes.

#### 4.2.2. GPRS section

The *GPRS* section contains the settings for your mobile network. You must specify your **APN**, **username**, **password**, and SIM **PIN**. You can leave empty those parameters that are not required by your mobile operator.

#### 4.2.3. MQTT section

Here you must specify the settings of your MQTT broker (server). The **Server** parameter is the domain name of your MQTT server (in the example above, *broker.greenhouse.home* is used). The **Port** parameter is the MQTT broker port number (in the example above it is *1883*). The **UserName** and **Password** parameters are the username and password for accessing the MQTT broker. The **ClientID** parameter is the unique client name of the MQTT broker. You can leave it as is.

#### 4.2.4. Sensors section

In this section you must specify the addresses of your temperature sensors. In the **Count** parameter, specify the number of sensors used. Then, in each **Address_n** parameter, the *sensor address* must be specified. **N** corresponds to the MQTT message number (*greenhouse/sensors/0*, *greenhouse/sensors/1*, and so on) in the MQTTThing plugin configuration.

#### 4.2.5. INI file format

The firmware uses a deliberately small and strict INI parser. It never tries to guess what you meant: a line is either parsed exactly as described below or ignored, and a missing required key rejects the whole file. The parser produces no error messages, so the first visible symptom is usually that the board sends no data at all.

**File**

- The file must be named `config.txt` and placed in the root of the SD card. Any other name or a subdirectory is not found.
- Save it as plain ASCII **without a BOM**. A UTF-8 BOM corrupts the very first line, so `[Board]` is not recognised and the whole file is rejected.
- Both LF and CRLF line endings are accepted.
- A line must not be longer than **127 characters**, including the key, the `=`, the value and any comment. The parser reads a line into a fixed 128-byte buffer; a longer line is consumed but discarded. If that line held a required setting, the file is rejected (see 4.2.6). Keep lines shorter than 120 characters to leave a margin.
- Empty lines are ignored.

**Sections**

- A section header is `[Name]` alone on its line.
- Only four names are recognised: `Board`, `GPRS`, `MQTT`, `Sensors`.
- Names are case-insensitive: `[board]` and `[Board]` are the same section. Spaces inside the brackets are tolerated, so `[ Board ]` equals `[Board]`.
- Nothing may follow the closing bracket: `[Board] ; comment` invalidates the line.
- The order of sections does not matter. A section may appear more than once, but only its first occurrence is read: the parser stops at the next section header and never reaches the duplicate. All required keys must therefore be in the first occurrence; if one is missing there, the file is rejected, and the later duplicate is not used as a fallback. If a key occurs more than once inside the first occurrence, the first value wins.

**Keys and values**

- A setting is written as `Key=Value`. The key must not be empty, so a line such as `=120000000` is discarded.
- Spaces and tabs around `=` are removed. Spaces inside a value are preserved.
- A value must not contain `=`: a line such as `ClientID=gh=x` is discarded.
- Keys are case-insensitive (`PIN`, `Pin` and `pin` are the same key). Values are case-sensitive.
- Unknown keys and unknown sections are ignored silently. A typo in a required key name, however, makes that key missing and rejects the whole file; the parser does not tell you which key is wrong.

**Comments**

- A line whose first non-space character is `#` or `;` is a comment.
- Inline comments are **not** supported. Do not write `Port=1883 ; broker port`. For a number any trailing text makes the line invalid and the file is rejected; for a string the entire text `1883 ; broker port` becomes the value, and the setting is silently wrong. Put comments on their own lines.

**Numbers**

- All numeric values are unsigned decimal integers. Hexadecimal (`0x75B`), units (`15m`) and signs (`-1`) are not supported.
- `0` is rejected for every numeric key.
- Trailing characters after a number are rejected: `Port=1883abc` makes the file invalid.

**Required keys**

Every key in the table below must be present, even when its value is allowed to be empty. A missing key rejects the whole file.

| Section | Key | Value |
|:--------|:----|:------|
| `Board` | `ShortSleep` | microseconds, greater than 0 |
| `Board` | `LongSleep` | microseconds, greater than 0 |
| `GPRS` | `APN` | key required, value may be empty |
| `GPRS` | `UserName` | key required, value may be empty |
| `GPRS` | `Password` | key required, value may be empty |
| `GPRS` | `Pin` | key required, value may be empty, up to 4 characters |
| `MQTT` | `Server` | non-empty |
| `MQTT` | `Port` | 1 to 65535 |
| `MQTT` | `UserName` | key required, value may be empty |
| `MQTT` | `Password` | key required, value may be empty |
| `MQTT` | `ClientID` | key required, value may be empty |
| `Sensors` | `Count` | 1 to 10 |
| `Sensors` | `Address_0` … `Address_N-1` | non-zero 64-bit decimal number |

Both sleep values are **microseconds**, as described in 4.2.1. A value written in milliseconds is accepted silently and makes the board sleep 1000 times shorter than intended.

Length limits also apply: APN, GPRS user name and GPRS password are limited to 64 characters, the SIM PIN to 4 (an 8-digit PIN cannot be used), the MQTT server name to 128, and the MQTT user name, password and client ID to 64. A longer value rejects the file.

#### 4.2.6. Consequences of a malformed file

The parser does not report what exactly is wrong. A malformed file is either rejected as a whole or accepted with wrong values; in both cases no data is published. If the file is rejected, the firmware falls back to the default 15-minute sleep (the same interval used when the SD card is missing) and does nothing else, so the red LED does not start blinking as described in 4.3.

| Mistake | Consequence |
|:--------|:------------|
| Line longer than 127 characters | The line is discarded. If it was a required setting, the file is rejected and the board falls back to the default 15-minute sleep. No message is shown. |
| Misspelled section name (`[MQTTT]`) | The section is not found, its keys are missing, the file is rejected. |
| Misspelled key name (`Portt=`) | The key is missing, the file is rejected. |
| Missing key | The file is rejected. |
| Key placed in the wrong section | The key is not found in its own section and the file is rejected. Keys from other sections are never used. |
| Key only in a repeated section | Only the first occurrence of the section is read; the second is ignored, so the key is considered missing and the file is rejected. |
| Inline comment | For strings the comment becomes part of the value, so the setting is wrong. For numbers the line is invalid and the file is rejected. |
| `=` inside a value | The line is discarded, the key becomes missing, the file is rejected. |
| UTF-8 BOM or non-ASCII characters | The first section or a value is corrupted: the file is rejected or a wrong string is used. |
| Sleep value written in milliseconds | Accepted silently; the board sleeps 1000 times shorter than intended, wakes constantly and drains the battery. |
| `ShortSleep=0` or `LongSleep=0` | The file is rejected; the default 15-minute sleep is used. |
| `Count` larger than the number of `Address_n` keys | The missing address is not found, the file is rejected. |
| More sensors connected than `Count` | The extra sensors are ignored; only the first `Count` addresses are read. |
| Wrong sensor address | The file is accepted, but that sensor always reports no temperature. The firmware publishes `nan` for it, which the logger stores as an empty value, so the loss of data is visible in the chart. |

Before copying the file to the SD card, check it against this list: ASCII without a BOM, one setting per line, comments only on their own lines, every required key present, and no line longer than 127 characters.

### 4.3. Hardware verification

Everything is ready for the first check. Connect the sensors to the controller board, insert the SD card with the configuration file, insert the SIM card, and turn on the board.

If everything was assembled correctly and the configuration file is correct, then after a few seconds the red LED next to the modem will start blinking, indicating an attempt to send data. After the LED turns off, wait a bit. If it starts blinking again after about 2 minutes, then the data was not transmitted to the server. In this case, check your server settings, router, MQTT broker, and everything related to the local network and Internet.

If the LED starts blinking again after about 15 minutes, then the data was successfully transmitted and you should see the current temperature in the Home app.

If the LED does not start blinking after turning on for a long time, then there is a problem with the configuration file. Turn off the board, remove the SD card, and check the configuration file.

## 5. Temperature logger

The project contains two applications: the **Temperature Logger** service and the **Temperature Monitor** web application. The applications are written in Python and JavaScript. **Python 3.11** and the **nginx** web server are required. In this section you will find detailed instructions for installing everything necessary. At [this](https://greenhouse.dronetales.net) link you can see how it looks in reality.

<img width="1680" height="1050" alt="Screenshot — 2026-05-30 at 21 35 41" src="https://github.com/user-attachments/assets/57321409-9ff9-43b6-a319-9f182bb773a2" />

### 5.1. Installing dependencies

To run these applications, you will need Python 3.11 and nginx. If you already have one of these applications installed, just skip the corresponding step.

#### 5.1.1. Installing Python

First, let's install Python 3.11. To do this, connect to your HomeBridge server via SSH and run the following command:

```
sudo apt update
sudo apt install python3.11 python3.11-venv
```

#### 5.1.2. Installing nginx

Now we need to install nginx and certbot. The latter is needed to obtain an SSL certificate from the Let's Encrypt service. To install nginx, run the following command:

`sudo apt install nginx certbot python3-certbot-nginx`

### 5.2. Preparing directories

All application files will be stored in the /opt/greenhouse/ directory. The directory structure should look as shown below:

```
/opt/greenhouse/  
├── static/  
│   ├── css/  
│   │   └── style.css         # Styles definitions for web pages  
│   │  
│   └── js/  
│       ├── app.js            # Dashboard frontend  
│       ├── chart.js          # Chart.js library (see 5.2.2)  
│       ├── date-adapter.js   # Date-time adapter  
│       └── sensors.js        # Sensors page frontend  
│  
├── templates/  
│   ├── index.html            # Dashboard page  
│   └── sensors.html          # Sensors configuration page  
│  
├── .venv/                    # Python virtual environment  
├── const.py                  # Constants used by both applications  
├── db.py                     # Database settings  
├── logger.py                 # Temperature logger application  
├── sensors.py                # Sensors configuration  
├── server.py                 # Flask web application  
└── settings.py               # Application settings  
```

The owner of all directories must be the current user. In my case, this is the *homebridge* user. In the command below, replace *homebridge* with your username.

```
sudo mkdir /opt/greenhouse
sudo chown homebridge:homebridge /opt/greenhouse
cd /opt/greenhouse
mkdir static
mkdir static/css
mkdir static/js
mkdir templates
```

#### 5.2.1. Setting up the Python virtual environment

```
python3.11 -m venv .venv
source .venv/bin/activate
pip install Flask waitress paho-mqtt
source deactivate
```

The logger needs **paho-mqtt** on top of Flask and waitress — without it the service will not start. The same three packages are listed in *requirements.txt* in the *Logger* directory, so after copying the files (see 5.2.3) you can simply run `pip install -r requirements.txt`.

#### 5.2.2. Downloading the Chart.js library

```
cd /opt/greenhouse/static/js
wget -O chart.js https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js
```

#### 5.2.3. Installing application files

Now copy all files from the **Logger** directory to the **/opt/greenhouse** directory on your **HomeBridge** server. If you encounter any problem during copying, you can use the following trick: use the nano text editor on your HomeBridge server, open the file locally, and copy-paste the contents of the corresponding file into nano. Not the fastest method, but it is 100% workable.

Do not forget to modify the **settings.py** file by updating the following lines:

```
MQTT_SERVER     = "mqtt_server_ip"
MQTT_USER_NAME  = "mqtt_user_name"
MQTT_PASSWORD   = "mqtt_password"
```

Replace *mqtt_server_ip* with the correct IP address of your MQTT broker; *mqtt_user_name* with the correct username; and *mqtt_password* with the correct password.

Also set the path to the database in *const.py*:

```
DATABASE_FILE_NAME = "./greenhouse.db"
```

You can use an absolute path or a path relative to the working directory. With `WorkingDirectory=/opt/greenhouse`, the value above resolves to `/opt/greenhouse/greenhouse.db`.

#### 5.2.4. Web interface credentials

The sensors configuration page is protected by HTTP basic auth. The login and password are two constants at the top of *sensors.py*:

```
USERNAME = 'admin'
PASSWORD = 'greenhouse'
```

These are demo values, not secrets. Change them in *sensors.py* before exposing the dashboard to the Internet, then restart the web service (see 5.3.1).

#### 5.2.5. Sensor names

Sensor names are labels for the web interface only. They are stored in the `SENSORS` table, shown in the table on the sensors page and used in the legend of the dashboard chart. They are not sent to the controller and have no effect on `config.txt`: the MQTT topic number (`greenhouse/sensors/0`, `1`, …) is defined by the order of the `Address_n` keys, not by the name. Renaming a sensor keeps its history, because measurements are linked to the numeric ID, not to the name.

Names are edited on the sensors page (`/sensors`). The numeric IDs have a fixed meaning:

| ID | Measurement | Default name |
|:---|:------------|:-------------|
| `1` | Battery capacity, % | `Capacity` |
| `2` | Battery voltage, V | `Voltage` |
| `100`–`109` | Temperature sensors, index 0–9 | `Street`, `Left`, `Middle`, `Right` for 100–103; 104–109 have no default |

ID `100` corresponds to the MQTT topic `greenhouse/sensors/0`, `101` to `greenhouse/sensors/1`, and so on. The index is the order of the `Address_n` keys in `config.txt`. The first four temperature sensors (100–103) are created automatically with the default names above. If you configure more than four temperature sensors, add the missing IDs (104–109) on the sensors page; otherwise the foreign-key constraint rejects their measurements: they are not stored and not shown in the chart. The logger prints the rejected sensor ID to its log, so the missing sensor can be added later.

Names are labels only and can be changed; the table above lists the default names created by the database initialisation.

- Use plain text from 1 to 100 characters. The input field limits the length to 100 characters, and the server enforces the same limit, removes leading and trailing spaces and rejects control characters.
- Names are escaped by the web interface before they are placed on the page, so quotes and HTML characters such as `<`, `>` and `&` are safe. Keep names plain text; they are displayed in the chart legend and the sensor table.
- Spaces inside a name are preserved. Names do not have to be unique; only the numeric ID identifies a sensor.
- Non-ASCII names (for example Cyrillic) are allowed and work. Keep them short, because the chart legend has limited space.

### 5.3. Installing and starting the system service

Now we need to configure the applications so that they run as a system service.

**How the applications must be started.** Both services must be started as scripts from the application directory: `/opt/greenhouse/.venv/bin/python server.py` and `/opt/greenhouse/.venv/bin/python logger.py`, with `WorkingDirectory=/opt/greenhouse`. They create the database only when they run as `__main__`; starting the web application through `waitress-serve`, Gunicorn, Flask CLI or by importing `server.app` skips the database creation. The database path in `const.py` is used as is; it may be absolute or relative to the working directory, so keep `WorkingDirectory` consistent if you choose a relative path. The systemd units below already follow this requirement. If you use another launcher, create the database once before starting the application.

`WorkingDirectory` is a systemd `[Service]` option. It sets the working directory of the process before the applications start. Both units below set it to `/opt/greenhouse`; keep the same value for both services when the database path is relative, otherwise they will open different database files. If the option is omitted, a system service starts with `/` as its working directory.

#### 5.3.1. Starting the web application as a system service

Run the following command:

`sudo nano /etc/systemd/system/greenhouse-web.service`

Then insert the following content into the created file:

```
[Unit]
Description=Greenhouse Web Dashboard
After=network.target

[Service]
Type=simple
User=homebridge
Group=homebridge
WorkingDirectory=/opt/greenhouse
ExecStart=/opt/greenhouse/.venv/bin/python /opt/greenhouse/server.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start the service.

```
sudo systemctl daemon-reload
sudo systemctl enable greenhouse-web
sudo systemctl start greenhouse-web
```

#### 5.3.2. Starting the Logger application as a system service

Run the following command:

`sudo nano /etc/systemd/system/greenhouse-logger.service`

Then insert the following content into the created file:

```
[Unit]
Description=Greenhouse MQTT Logger
After=network.target

[Service]
Type=simple
User=homebridge
Group=homebridge
WorkingDirectory=/opt/greenhouse
ExecStart=/opt/greenhouse/.venv/bin/python /opt/greenhouse/logger.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enabling and starting the **Logger** service.

```
sudo systemctl daemon-reload
sudo systemctl enable greenhouse-logger
sudo systemctl start greenhouse-logger
```

### 5.4. Configuring nginx

Run the following command:

`sudo nano /etc/nginx/sites-available/greenhouse`

Insert the following content into the created file.

```
server {
    listen 80;
    server_name chart.greenhouse.home;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Replace *chart.greenhouse.home* with your domain name.

Enable the site.

```
sudo ln -s /etc/nginx/sites-available/greenhouse /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 5.5. Obtaining an SSL certificate

`sudo certbot --nginx -d chart.greenhouse.home`

replace *chart.greenhouse.home* with your domain name.

Follow the instructions. Certbot will automatically modify the Nginx configuration to work with SSL and the HTTPS protocol.

#### 5.5.1. Setting up SSL certificate auto-renewal

Certbot will configure the systemd timer itself. Check that it is active:

`sudo systemctl status certbot.timer`

You can check the auto-renewal process with the following command:

`sudo certbot renew --dry-run`

Restart nginx:

`sudo nginx -t && sudo systemctl reload nginx`

### 5.6. Dashboard time ranges and aggregation

The dashboard does not always plot raw measurements. Up to seven days every stored reading is shown; longer ranges are aggregated by the server so that the chart stays readable and the response stays small.

| Range | Aggregation | Points per sensor | X axis |
|:------|:------------|:------------------|:-------|
| up to 7 days | raw readings (~15 min each) | up to 672 | hours up to 2 days, days after that |
| 8–31 days | median per hour | up to 744 | days |
| 32–92 days | median per day | up to 92 | days |
| 93–1095 days | median per week | up to 157 | months |
| more than 1095 days | mean per 30 days | up to 120 per 10 years | years |

The intervals have a fixed length and start at the beginning of the selected range; they are deliberately not aligned to calendar days, weeks or months. This keeps the result independent of the server time zone.

Up to 1095 days every aggregated point is the **median** of the raw readings in its interval: a single failed reading does not move the point. Longer ranges use the **arithmetic mean** of the raw readings: with 30-day buckets a single reading is negligible, and an exact median over millions of rows would make the dashboard too slow. In both cases the point carries the minimum, the maximum and the number of samples; hovering over the point shows them, for example `Zone 1: 24.5 (min 21.2, max 28.7, n=96)`. The minimum and maximum are kept in the tooltip because the point value alone can hide a short spike.

Lost measurements are stored as an empty value (see 4.2.6) and are skipped during aggregation. An interval without a single reading is therefore absent from the result and the chart shows a gap at that place: a gap means lost data, not zero.

**Browser cache.** The dashboard scripts are referenced as `/static/js/app.js?v=2` and `/static/js/date-adapter.js?v=2` in `templates/index.html`; the sensors page uses `/static/js/sensors.js?v=3` in `templates/sensors.html`. Bump that number whenever you change one of these files, otherwise browsers keep the previous version in their cache.

**I hope I have not forgotten anything important.**

If you have any questions, you can ask them in my [Telegram channel](https://t.me/drone_tales).
