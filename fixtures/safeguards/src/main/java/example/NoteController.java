package example;

import jakarta.validation.Valid;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class NoteController {
    @PostMapping("/notes")
    @PreAuthorize("hasRole('WRITER')")
    public String save(@RequestBody @Valid NoteInput input) {
        return input.label;
    }
}
