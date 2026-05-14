# AirSense CLI

A command-line interface tool that wraps a public air quality API (e.g., OpenAQ) to provide real-time and historical air quality information for specified locations. Users can query current air pollution levels (e.g., PM2.5, Ozone, CO, NO2) by city, country, or geographic coordinates. The tool allows for saving and retrieving favorite locations, enabling quick lookups of frequently monitored areas. It can also display recent trends or historical snapshots, helping users understand changes in air quality over time. This project aims to empower individuals with easy access to crucial environmental data, assisting in decisions regarding outdoor activities, health management, and general environmental awareness. It strictly adheres to using free, public APIs and common Python libraries, ensuring accessibility and ease of development for beginners to low-intermediate developers.

## Table of Contents

- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Modules](#modules)
- [Future Work](#future-work)
- [License](#license)

## Installation

```bash
git clone <repo-url>
cd airsense-cli
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

Run the main entry point to start AirSense CLI.

## Project Structure

```
├── cli.py
├── api_client.py
├── favorites_manager.py
├── config.py
├── data_formatter.py
├── geocoder.py
├── history_manager.py
├── cache_manager.py
├── export_manager.py
├── requirements.txt
└── README.md
```

## Modules

- **cli**: Core module for cli functionality.
- **api**: Core module for api functionality.
- **core**: Core module for core functionality.
- **config**: Core module for config functionality.
- **utils**: Core module for utils functionality.

## Future Work

- [ ] Add comprehensive test suite
- [ ] Implement CI/CD pipeline
- [ ] Add Docker support
- [ ] Improve error handling and edge cases
- [ ] Add configuration documentation
- [ ] Performance optimization

## License

This project is licensed under the MIT License.
