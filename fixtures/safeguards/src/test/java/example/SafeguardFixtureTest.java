package example;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.http.MediaType;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.MOCK)
@AutoConfigureMockMvc
@ActiveProfiles("guarded")
class SafeguardFixtureTest {
    @Autowired MockMvc mvc;

    @Test void roleIsRequiredForOwnedFixture() throws Exception {
        mvc.perform(post("/notes").with(csrf()).with(user("fixture-reader").roles("READER"))
                .contentType(MediaType.APPLICATION_JSON).content("{\"label\":\"note\"}"))
                .andExpect(status().isForbidden());
    }

    @Test void blankLabelIsRejectedForOwnedFixture() throws Exception {
        mvc.perform(post("/notes").with(csrf()).with(user("fixture-writer").roles("WRITER"))
                .contentType(MediaType.APPLICATION_JSON).content("{\"label\":\"\"}"))
                .andExpect(status().isBadRequest());
    }

    @Test void validOwnedFixtureRequest() throws Exception {
        mvc.perform(post("/notes").with(csrf()).with(user("fixture-writer").roles("WRITER"))
                .contentType(MediaType.APPLICATION_JSON).content("{\"label\":\"note\"}"))
                .andExpect(status().isOk());
    }
}
