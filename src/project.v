`default_nettype none

module tt_um_ew_iqmag (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);

    reg signed [7:0] i_reg;
    reg signed [7:0] q_reg;
    reg        [15:0] power_reg;

    wire load_i  = uio_in[0];
    wire load_q  = uio_in[1];
    wire compute = uio_in[2];

    wire valid_command =
        (load_i && !load_q && !compute) ||
        (!load_i && load_q && !compute) ||
        (!load_i && !load_q && compute);

    wire signed [15:0] i_square = i_reg * i_reg;
    wire signed [15:0] q_square = q_reg * q_reg;

    wire [15:0] power_next =
        $unsigned(i_square) + $unsigned(q_square);

    always @(posedge clk) begin
        if (!rst_n) begin
            i_reg     <= 8'sd0;
            q_reg     <= 8'sd0;
            power_reg <= 16'd0;
        end else if (valid_command) begin
            if (load_i)
                i_reg <= ui_in;
            else if (load_q)
                q_reg <= ui_in;
            else if (compute)
                power_reg <= power_next;
        end
    end

    assign uo_out =
        uio_in[3] ? power_reg[15:8] : power_reg[7:0];

    assign uio_out = 8'd0;
    assign uio_oe  = 8'd0;

    wire _unused = &{ena, uio_in[7:4], 1'b0};

endmodule

`default_nettype wire
