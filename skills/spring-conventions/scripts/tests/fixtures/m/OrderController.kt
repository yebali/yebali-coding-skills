package x

import io.swagger.v3.oas.annotations.Operation
import io.swagger.v3.oas.annotations.tags.Tag
import org.springframework.http.HttpStatus
import org.springframework.web.bind.annotation.DeleteMapping
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestMapping
import org.springframework.web.bind.annotation.ResponseStatus
import org.springframework.web.bind.annotation.RestController

@Tag(name = "Orders") // HIT CTL-10
@RestController
@RequestMapping("/orders") // HIT CTL-2
class OrderController {
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED) // HIT CTL-20
    fun createOrder() = Unit

    @Operation(summary = "Delete an order that has not been paid")
    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    fun deleteOrder() = Unit
}
