# Cybersecurity Telegram Bot

## Overview

A Telegram bot built with Python that provides basic cybersecurity tools and educational features. It allows users to generate secure passwords, evaluate password strength, participate in cybersecurity quizzes, and receive cybersecurity advice.

The bot also supports daily automated notifications, user subscriptions, and an administrator panel for managing quiz questions and advice.

## Features

- **Password generation** – Generates random passwords with configurable lengths.
- **Password strength evaluation** – Analyzes passwords and provides a strength score, classification, and improvement suggestions.
- **Cybersecurity quizzes** – Offers two categories:
  - `Casual` – General cybersecurity knowledge and basic security practices.
  - `Professional` – More specialized cybersecurity topics, including penetration testing, network vulnerabilities, and malware analysis.
- **Quiz results** – Stores completed attempts and displays individual scores, correct answers, and completion dates.
- **Cybersecurity advice** – Provides randomly selected security recommendations.
- **Daily notifications** – Automatically sends one randomly selected piece of advice to subscribed users every day at 12:00 (Europe/Kyiv).
- **Subscription management** – Allows users to subscribe to or unsubscribe from daily notifications.
- **Administrator panel** – Allows authorized administrators to add quiz questions and cybersecurity advice.
- **Interactive menus** – Provides keyboard-based navigation between the bot's main features.

## Available Commands

| Command | Description |
|---|---|
| `/start` | Starts the bot and registers the user for daily advice. |
| `/help` | Displays available commands and instructions. |
| `/menu` | Opens the main navigation menu. |
| `/password [length]` | Generates a password (20 characters by default). |
| `/check [password]` | Evaluates password strength. |
| `/quiz` | Starts a casual cybersecurity quiz. |
| `/quiz casual` | Starts a general cybersecurity quiz. |
| `/quiz professional` | Starts a professional cybersecurity quiz. |
| `/results` | Displays previous quiz results. |
| `/advice` | Provides random cybersecurity advice. |
| `/subscribe` | Subscribes to daily advice notifications. |
| `/unsubscribe` | Cancels the daily advice subscription. |
| `/admin` | Opens the administrator panel (authorized users only). |
| `/cancel` | Cancels an ongoing administrator operation. |

## Project Structure

The application uses a modular structure:

- `src/config.py` – Stores administrator configuration.
- `src/estimator.py` – Implements password strength evaluation.
- `src/generator.py` – Implements password generation.
- `src/identity.py` – Stores Telegram bot credentials.
- `src/menu.py` – Defines the main menu and inline keyboard layouts.
- `src/notifications.py` – Handles notification delivery and associated media.

The main application module handles command registration, message and callback processing, database operations, quiz logic, subscriptions, and scheduled tasks.

## Database

The application uses SQLite and maintains two databases:

### `identifier.sqlite`

Stores quiz-related information:

- `questions` – Quiz questions, categories, and point values.
- `options` – Available answers and their correctness.
- `quiz_sessions` – Active and completed quiz sessions.
- `session_questions` – Questions assigned to individual quiz sessions.
- `quiz_answers` – User answers and awarded points.
- `quiz_results` – Final statistics for completed quizzes.

### `advice.sql`

Stores advice and subscription information:

- `advice` – Available cybersecurity recommendations.
- `subscribers` – Telegram chat IDs subscribed to daily notifications.
- `daily_advice` – Stores date-to-advice associations.

Database tables are initialized automatically when the application starts. The quiz database also supports migration to the question-category schema and automatic insertion of predefined questions.

## Installation and Configuration

1. Install Python and the required dependencies:

   ```bash
   pip install pyTelegramBotAPI APScheduler
   ```

2. Configure the bot token in `src/identity.py`.

3. Configure authorized administrator Telegram IDs in `src/config.py`.

4. Ensure that the `src` package and its modules are available.

5. Run the main application module:

   ```bash
   python main.py
   ```

The application initializes its databases, registers bot commands, populates predefined questions and advice, starts the notification scheduler, and begins polling Telegram for incoming updates.

## Administrator Functionality

Administrators can access the administrative panel through `/admin`.

The panel provides two operations:

- **Add quiz question** – Creates a question by specifying its category, question text, answer options, correct answer, and point value.
- **Add advice** – Adds a new cybersecurity recommendation to the advice database.

Question validation includes category restrictions (`casual` or `professional`), 2–10 unique answer options, a valid correct-answer index, and a point value between 1 and 100.

Administrative operations are restricted to Telegram IDs listed in `ADMIN_IDS`.

## Technologies

- **Python** – Application logic.
- **pyTelegramBotAPI (TeleBot)** – Telegram Bot API integration.
- **SQLite3** – Persistent storage.
- **APScheduler** – Automated daily notifications.
