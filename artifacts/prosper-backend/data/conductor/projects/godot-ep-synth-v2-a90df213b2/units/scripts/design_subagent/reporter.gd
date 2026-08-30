## Design Reporter Module
## Generates human-readable validation reports.

class_name DesignReporter

enum Severity { LOW, MEDIUM, HIGH }

static func generate_report(validation_results: Array) -> String:
	var report_lines := []
	var error_count := 0
	var warn_count := 0
	var info_count := 0

	# Sort by severity (high first)
	var sorted_results := validation_results.duplicate()
	sorted_results.sort_custom(_sort_by_severity)

	for result in sorted_results:
		var severity_str := _severity_to_string(result.get("severity", "medium").to_lower())
		var line := "[%s] %s: %s" % [
			severity_str,
			result.get("rule", "unknown"),
			result.get("message", "No message provided")
		]
		report_lines.append(line)

		match result.get("type", "info"):
			"error":
				error_count += 1
			"warn":
				warn_count += 1
			_:
				info_count += 1

	# Add summary
	report_lines.append("")
	report_lines.append("---")
	report_lines.append("Summary: %d errors, %d warnings, %d infos" % [error_count, warn_count, info_count])

	return "\n".join(report_lines)

static func _sort_by_severity(a: Dictionary, b: Dictionary) -> bool:
	var a_severity := a.get("severity", "medium").to_lower()
	var b_severity := b.get("severity", "medium").to_lower()
	var severity_order := {"high": 0, "medium": 1, "low": 2}
	return severity_order.get(a_severity, 3) < severity_order.get(b_severity, 3)

static func _severity_to_string(severity: String) -> String:
	match severity:
		"high":
			return "ERROR"
		"medium":
			return "WARN"
		_:
			return "INFO"