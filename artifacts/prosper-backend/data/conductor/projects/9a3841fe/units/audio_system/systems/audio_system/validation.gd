extends RefCounted

## Validates audio file paths and checks for potential issues
## Used by AudioManager to prevent runtime errors

class_name AudioValidator

enum ValidationResult { OK, FILE_NOT_FOUND, INVALID_FORMAT, EMPTY_PATH }

func validate_audio_path(path: String) -> ValidationResult:
	if path.is_empty():
		return ValidationResult.EMPTY_PATH

	if not ResourceLoader.exists(path):
		return ValidationResult.FILE_NOT_FOUND

	var resource = ResourceLoader.load(path)
	if resource == null:
		return ValidationResult.FILE_NOT_FOUND

	if not (resource is AudioStream or resource is AudioStreamMP3 or resource is AudioStreamOGGVorbis or resource is AudioStreamWAV):
		return ValidationResult.INVALID_FORMAT

	return ValidationResult.OK

func get_validation_error_message(result: ValidationResult) -> String:
	match result:
		ValidationResult.OK: return "Validation passed"
		ValidationResult.FILE_NOT_FOUND: return "Audio file not found"
		ValidationResult.INVALID_FORMAT: return "Invalid audio format"
		ValidationResult.EMPTY_PATH: return "Empty audio path"
	return "Unknown validation error"

func is_valid_audio_stream(stream: AudioStream) -> bool:
	return stream != null and stream.get_length() > 0.0