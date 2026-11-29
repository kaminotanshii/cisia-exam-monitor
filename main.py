from monitor import run_monitor


def main():
    print("=" * 40)
    print("CISIA CENT-S MONITOR")
    print("=" * 40)

    result = run_monitor()

    print("-" * 40)
    print(f"Total sessions: {len(result['sessions'])}")

    print(
        "New available sessions: "
        f"{len(result['newly_available'])}"
    )

    print("State saved.")
    print("Monitoring finished.")


if __name__ == "__main__":
    main()
