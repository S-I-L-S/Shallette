// Assemble multi-resolution native icons from the rendered SVGs (Zig 0.14).
const std = @import("std");
const sizes = [_]u16{ 16, 32, 48, 64, 128, 256, 512, 1024 };
const mac_entries = [_]struct { kind: *const [4]u8, index: usize }{
    .{ .kind = "icp4", .index = 0 }, .{ .kind = "icp5", .index = 1 },
    .{ .kind = "icp6", .index = 3 }, .{ .kind = "ic07", .index = 4 },
    .{ .kind = "ic08", .index = 5 }, .{ .kind = "ic09", .index = 6 },
    .{ .kind = "ic10", .index = 7 }, .{ .kind = "ic11", .index = 1 },
    .{ .kind = "ic12", .index = 3 }, .{ .kind = "ic13", .index = 5 },
    .{ .kind = "ic14", .index = 6 },
};

pub fn main() !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const allocator = arena.allocator();
    var images: [sizes.len][]const u8 = undefined;
    const dir = std.fs.cwd();
    for (sizes, 0..) |px, i| {
        const name = try std.fmt.allocPrint(allocator, "default{d}.png", .{px});
        const data = try dir.readFileAlloc(allocator, name, 16 << 20);
        if (data.len < 33 or !std.mem.eql(u8, data[0..8], "\x89PNG\r\n\x1a\n") or
            std.mem.readInt(u32, data[16..20], .big) != px or
            std.mem.readInt(u32, data[20..24], .big) != px) return error.InvalidIcon;
        images[i] = data;
    }

    const ico = try dir.createFile("shallette.ico", .{});
    defer ico.close();
    const win = ico.writer();
    const count = 6;
    try win.writeAll(&.{ 0, 0, 1, 0, count, 0 });
    var offset: u32 = 6 + count * 16;
    for (images[0..count], 0..) |data, i| {
        const wh: u8 = @truncate(sizes[i]); // ICO represents 256 as 0.
        try win.writeAll(&.{ wh, wh, 0, 0, 1, 0, 32, 0 });
        try win.writeInt(u32, @intCast(data.len), .little);
        try win.writeInt(u32, offset, .little);
        offset += @intCast(data.len);
    }
    for (images[0..count]) |data| try win.writeAll(data);

    const icns = try dir.createFile("shallette.icns", .{});
    defer icns.close();
    const mac = icns.writer();
    var total: u32 = 8;
    for (mac_entries) |entry| total += @intCast(8 + images[entry.index].len);
    try mac.writeAll("icns");
    try mac.writeInt(u32, total, .big);
    for (mac_entries) |entry| {
        const img = images[entry.index];
        try mac.writeAll(entry.kind);
        try mac.writeInt(u32, @intCast(8 + img.len), .big);
        try mac.writeAll(img);
    }
}
