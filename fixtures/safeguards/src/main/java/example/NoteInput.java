package example;

import jakarta.validation.constraints.NotBlank;

public class NoteInput {
    @NotBlank
    public String label;
    public String tenantId;
}
